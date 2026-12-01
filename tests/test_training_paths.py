"""Exercise the public training commands in a relocated project without a GPU."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from PIL import Image


ROOT = Path(__file__).resolve().parents[1]


class TrainingPaths(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="zoomlynx site ")
        self.addCleanup(temp.cleanup)
        self.site = Path(temp.name)
        self.repo = self.site / "release copy"
        for name in ("data", "configs", "training"):
            shutil.copytree(ROOT / name, self.repo / name)
        self.capture = self.site / "downstream args.json"
        self.env = {
            "HOME": str(self.site), "PATH": os.environ["PATH"],
            "PYTHONDONTWRITEBYTECODE": "1", "CAPTURE": str(self.capture),
        }
        self.swift = self.site / "tools" / "swift probe"
        self.swift.parent.mkdir()
        self.swift.write_text(
            "#!/usr/bin/env python3\nimport os, json, sys\n"
            "with open(os.environ['CAPTURE'], 'w') as f:\n"
            " json.dump([sys.argv[1:], os.environ.get('NPROC_PER_NODE'), "
            "os.environ.get('CUDA_VISIBLE_DEVICES')], f)\n"
        )
        self.swift.chmod(0o755)

    def cli(self, executable, script, *args, env=None, check=True):
        return subprocess.run([executable, str(self.repo / script), *map(str, args)],
                              env={**self.env, **(env or {})}, cwd=self.site,
                              capture_output=True, text=True, check=check, timeout=30)

    def swift_args(self, script, *args, **env):
        self.cli("bash", script, *args, env={"SWIFT_BIN": str(self.swift), **env})
        return json.loads(self.capture.read_text())

    def test_sft_both_tuners_and_deepspeed(self):
        for tuner, lr in [("lora", "1e-4"), ("full", "5e-6")]:
            with self.subTest(tuner=tuner):
                paths = {"MODEL": "model copy", "DATASET": "data copy/train.jsonl", "OUTPUT": "model output"}
                recipe = {} if tuner == "lora" else {"DEEPSPEED_CONFIG": "external configs/site.json"}
                argv, count, devices = self.swift_args(
                    "training/run_sft.sh", **paths, **recipe, TUNER=tuner, NPROC="2",
                    CUDA_VISIBLE_DEVICES="3,5", MAX_LEN="4096", GRAD_ACC="4", SEED="7",
                )
                self.assertEqual((argv[0], count, devices), ("sft", "2", "3,5"))
                options = dict(zip(argv[1::2], argv[2::2]))
                self.assertEqual(options["--model"], paths["MODEL"])
                self.assertEqual(options["--dataset"], paths["DATASET"])
                self.assertEqual(options["--output_dir"], paths["OUTPUT"])
                self.assertEqual(options["--tuner_type"], tuner)
                self.assertEqual(options["--learning_rate"], lr)
                self.assertEqual(options["--max_length"], "4096")
                self.assertEqual(options["--gradient_accumulation_steps"], "4")
                self.assertEqual(options["--seed"], "7")
                self.assertEqual(options["--deepspeed"], recipe.get("DEEPSPEED_CONFIG",
                                 str(self.repo / "configs/deepspeed_zero2.json")))

    def test_dpo_and_adapter_export(self):
        for ref in ["", "reference checkpoint"]:
            with self.subTest(reference=ref):
                argv, count, _ = self.swift_args(
                    "training/run_dpo.sh", MODEL="base model", DATASET="preference sets/pairs.jsonl",
                    OUTPUT="pref output", REF_MODEL=ref, NPROC="4", BETA="0.3",
                    DEEPSPEED_CONFIG="ds configs/custom.json",
                )
                self.assertEqual((argv[0], count), ("rlhf", "4"))
                options = dict(zip(argv[1::2], argv[2::2]))
                for key, value in {"--model":"base model", "--dataset":"preference sets/pairs.jsonl",
                                   "--output_dir":"pref output", "--rlhf_type":"dpo",
                                   "--deepspeed":"ds configs/custom.json", "--beta":"0.3"}.items():
                    self.assertEqual(options[key], value)
                self.assertEqual(options.get("--ref_model"), ref or None)
        argv, _, _ = self.swift_args("training/merge_lora.sh", "adapter dir", "merged dir")
        self.assertEqual(argv, ["export", "--adapters", "adapter dir", "--merge_lora", "true",
                                "--output_dir", "merged dir"])
        result = self.cli("bash", "training/run_dpo.sh", env={"SWIFT_BIN": str(self.swift)}, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("MODEL", result.stderr)

    def test_sft_dpo_data_and_reports(self):
        images = self.site / "original pictures"
        images.mkdir()
        Image.new("RGB", (40, 40)).save(images / "letter.png")
        terminal = json.dumps({"action":"answer", "answer":"<reasoning>Visible.</reasoning><answer>A</answer>"})
        sample = {"messages": [{"role":"system","content":"instruction"},
                               {"role":"user","content":"<image>\nWhich letter?"},
                               {"role":"assistant","content":terminal}], "images":["letter.png"]}
        source = self.site / "rows input.jsonl"
        source.write_text(json.dumps(sample)+"\n"+json.dumps(sample)+"\n")
        self.cli(sys.executable, "data/prepare_sft.py", "--input", source.name, "--image-root", images.name,
                 "--output", "sft output/train.jsonl", "--report", "sft reports/report.json", "--max-pixels", 100)
        row = json.loads((self.site / "sft output/train.jsonl").read_text())
        jpeg = Path(row["images"][0])
        self.assertTrue(jpeg.is_relative_to(self.site / "sft output/images_resized"))
        with Image.open(jpeg) as im:
            self.assertEqual(im.size, (10, 10))
        self.assertEqual(row["messages"], sample["messages"])
        self.assertEqual(json.loads((self.site / "sft reports/report.json").read_text())["errors"], {"duplicate_row":1})
        pair = {"images": [str(images / "letter.png"), "letter.png"], "messages": sample["messages"][:2],
                "chosen": "A", "rejected":"B"}
        source.write_text(json.dumps(pair)+"\n"+json.dumps(dict(pair, rejected="A"))+"\n")
        self.cli(sys.executable, "data/prepare_dpo.py", "--input", source.name, "--image-root", images.name,
                 "--output", "pref output/train.jsonl", "--report", "pref reports/report.json")
        row = json.loads((self.site / "pref output/train.jsonl").read_text())
        self.assertEqual(row["images"], [str(images / "letter.png")] * 2)
        self.assertEqual(row["rejected_response"], "B")
        self.assertEqual(row["messages"][-1], {"role":"assistant", "content":"A"})
        self.assertEqual(json.loads((self.site / "pref reports/report.json").read_text())["identical_pair"], 1)

    def test_reward_input_and_output(self):
        src = self.site / "labelled records.jsonl"
        src.write_text(json.dumps({"answer_correct": 1,"requires_call": True, "should_stop": True,
                                   "stopped": True, "n_calls": 4})+"\n")
        self.cli(sys.executable, "training/rl/zoom_reward.py", "--input", src.name,
                 "--output", "labelled results/scored.jsonl", "--w-answer", ".8",
                 "--w-call", ".5", "--w-stop", ".3", "--w-efficiency", ".4")
        row = json.loads((self.site / "labelled results/scored.jsonl").read_text())
        self.assertEqual(row.pop("reward"), 1.56)
        self.assertEqual(row, json.loads(src.read_text()))

    def test_verl_hydra_composition(self):
        # Replace only the vendor module. The real Hydra parser/loader resolves
        # the selected YAML, environment interpolations and final CLI overrides.
        package = self.site / "fake vendor/verl/trainer"
        package.mkdir(parents=True)
        (package.parent / "__init__.py").touch()
        (package / "__init__.py").touch()
        (package / "main_ppo.py").write_text(
            "from pathlib import Path\nimport hydra, os, json\nfrom omegaconf import OmegaConf\n"
            "@hydra.main(config_path=None, config_name=None, version_base=None)\n"
            "def main(cfg):\n Path(os.environ['CAPTURE']).write_text(json.dumps("
            "OmegaConf.to_container(cfg, resolve=True)))\nmain()\n"
        )
        interpreter = self.site / "python for trainer"
        interpreter.symlink_to(sys.executable)
        env = {"PYTHONPATH": str(package.parents[1]), "PYTHON_BIN": str(interpreter),
               "MODEL": str(self.site / "merged model"), "TRAIN_FILES": str(self.site / "train records.jsonl"),
               "VAL_FILES": str(self.site / "val records.jsonl"), "OUTPUT": str(self.site / "rl out, group A"),
               "NNODES":"2", "NPROC":"4"}
        for custom in (False, True):
            with self.subTest(custom_config=custom):
                external = self.site / "other configs/experiment.yaml"
                external.parent.mkdir(exist_ok=True)
                original = (self.repo / "training/rl/gspo_config.yaml").read_text()
                external.write_text(original + "\nselected_profile: custom\n")
                selection = {"CONFIG": str(external.relative_to(self.site))} if custom else {}
                self.cli("bash", "training/rl/run_gspo.sh", "trainer.save_freq=13", env={**env, **selection})
                cfg = json.loads(self.capture.read_text())
                self.assertEqual(cfg["data"]["train_files"], env["TRAIN_FILES"])
                self.assertEqual(cfg["data"]["val_files"], env["VAL_FILES"])
                self.assertEqual(cfg["actor_rollout_ref"]["model"]["path"], env["MODEL"])
                self.assertEqual(cfg["trainer"]["default_local_dir"], env["OUTPUT"])
                self.assertEqual(cfg["trainer"]["nnodes"], 2)
                self.assertEqual(cfg["trainer"]["n_gpus_per_node"], 4)
                self.assertEqual(cfg["trainer"]["save_freq"], 13)
                self.assertEqual(cfg["algorithm"]["adv_estimator"], "gspo")
                self.assertEqual(cfg.get("selected_profile"), "custom" if custom else None)


if __name__ == "__main__":
    unittest.main()
