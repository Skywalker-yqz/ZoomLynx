"""Exercise the evaluation CLIs with generated images and loopback-only HTTP fixtures."""

import base64
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "protocols/zoom_sr_v1_2_2_natural_causal_tool_turn"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_rows(path, rows):
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


def decode_image(url):
    with Image.open(io.BytesIO(base64.b64decode(url.split(",", 1)[1]))) as image:
        return image.convert("RGB")


@contextmanager
def fixture_service():
    calls = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            calls.append((self.path, self.headers.get("Authorization"), payload))
            if self.path in ("/sr/default", "/sr/override"):
                raw = decode_image(payload["image"])
                scale = payload["scale"]
                enlarged = raw.resize((raw.width * scale, raw.height * scale))
                buffer = io.BytesIO()
                enlarged.save(buffer, format="PNG")
                data_url = "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()
                reply = {"ok": True, "result": {"image": data_url}}
            elif self.path == "/judge/v1/chat/completions":
                content = json.dumps({"correct": True, "reason": "fixture result"})
                reply = {"choices": [{"message": {"content": content}}]}
            elif self.path == "/agent/v1/chat/completions":
                if len(payload["messages"]) == 2:
                    arguments = json.dumps({"image_idx": 0, "bbox_2d": [0, 0, 500, 500]})
                    tool_call = {"type": "function", "id": "call1", "function": {
                        "name": "zoom_and_super_resolve", "arguments": arguments}}
                    message = {"content": "I will inspect the sign.", "tool_calls": [tool_call]}
                else:
                    terminal = {"action": "answer", "answer": "<reasoning>Sign</reasoning><answer>OPEN</answer>"}
                    message = {"content": json.dumps(terminal)}
                reply = {"choices": [{"message": message}]}
            else:
                self.send_error(404)
                return
            body = json.dumps(reply).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}", calls
        finally:
            server.shutdown()
            thread.join()


class EvaluationPaths(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="zoom eval 路径 ")
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)

    def cli(self, script, *args, env=None, success=True):
        result = subprocess.run(
            [sys.executable, "-B", str(ROOT / "eval" / script), *map(str, args)],
            cwd=self.work, text=True, capture_output=True, timeout=25,
            env={**os.environ, "NO_PROXY": "127.0.0.1", "no_proxy": "127.0.0.1", **(env or {})},
        )
        if success:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0)
        return result

    def test_rollout_tool_observation_and_relocated_scores(self):
        image_root = self.work / "image library"
        image_root.mkdir()
        source = image_root / "标牌 sample.png"
        Image.new("RGB", (64, 64), (25, 70, 100)).save(source)
        row = {"sample_id": 17, "image": source.name, "question": "Read the sign.",
               "reference_answer": "OPEN", "question_type": "blank", "bucket": "necessary",
               "oracle_region_0_1000": [0, 0, 400, 500]}
        benchmark = self.work / "bench fixture.jsonl"
        write_rows(benchmark, [row, {**row, "sample_id": "another"}])
        template = self.work / "external protocol"
        (template / "custom").mkdir(parents=True)
        protocol = read_json(PROTOCOL / "protocol.json")
        protocol["system_prompt_file"] = "custom/instruction.txt"
        (template / protocol["system_prompt_file"]).write_text("Fixture instruction", encoding="utf-8")
        run = self.work / "rollout folder"

        with fixture_service() as (url, calls):
            protocol["executor"]["sr_endpoint"] = url + "/sr/default"
            protocol["executor"]["max_zoom_calls"] = 2
            (template / "protocol.json").write_text(json.dumps(protocol), encoding="utf-8")
            args = ["--benchmark", benchmark, "--protocol", template, "--base-url", url + "/agent/v1/",
                    "--model", "custom model", "--max-new-tokens", 37, "--workers", 2, "--limit", 1]
            self.cli("run_agent_eval.py", *args, "--max-turns", 2, "--image-root", image_root,
                     "--output-dir", run.name)
            self.assertEqual([request[0] for request in calls], [
                "/agent/v1/chat/completions", "/sr/default", "/agent/v1/chat/completions"])
            first, sr, second = [request[2] for request in calls]
            self.assertEqual((first["model"], first["max_tokens"]), ("custom model", 37))
            self.assertEqual(first["tools"], [protocol["tool"]])
            self.assertEqual(first["messages"][0]["content"], "Fixture instruction")
            self.assertEqual(first["messages"][1]["content"][0]["text"], row["question"])
            original = decode_image(first["messages"][1]["content"][1]["image_url"]["url"])
            self.assertEqual((original.size, original.getpixel((0, 0))), ((64, 64), (25, 70, 100)))
            self.assertEqual((decode_image(sr["image"]).size, sr["scale"], sr["method"], sr["out_format"]),
                             ((32, 32), 4, protocol["executor"]["sr_method"], "PNG"))
            returned = second["messages"][-1]["content"]
            observation = json.loads(returned[0]["text"])
            self.assertEqual((observation["status"], observation["remaining_zoom_calls"]), ("success", 1))
            self.assertEqual([decode_image(part["image_url"]["url"]).size for part in returned[1:]],
                             [(32, 32), (128, 128)])
            result = read_json(run / "rollout.jsonl")
            self.assertEqual((result["sample_id"], result["status"], result["final_answer"],
                              result["n_tool_calls"], result["score"]), ("17", "answer", "OPEN", 1, 1))
            self.assertEqual(Path(result["trace_path"]), run / "17/trace.json")
            self.assertEqual(read_json(Path(result["trace_path"]))["messages"], second["messages"])

            self.cli("run_agent_eval.py", *args, "--max-turns", 2, "--image-root", image_root,
                     "--output-dir", run.name, "--resume")
            self.assertEqual(len(calls), 3)
            self.assertEqual(len((run / "rollout.jsonl").read_text().splitlines()), 1)
            for name, row_path, image_args in (
                ("absolute", str(source), ["--image-root", "unrelated directory"]),
                ("cwd", str(source.relative_to(self.work)), []),
            ):
                write_rows(benchmark, [{**row, "image": row_path}])
                before = len(calls)
                self.cli("run_agent_eval.py", *args, "--max-turns", 1, *image_args, "--output-dir", name,
                         "--sr-url", url + "/sr/override")
                self.assertEqual([r[0] for r in calls[before:]], ["/agent/v1/chat/completions", "/sr/override"])
                self.assertEqual(read_json(self.work / name / "rollout.jsonl")["status"], "max_turns")

            moved = self.work / "relocated output"
            shutil.move(str(run), moved)
            rollout = moved / "rollout.jsonl"
            self.cli("summarize.py", "--benchmark", benchmark, "--rollout", rollout, "--out", "summary.json")
            summary = read_json(self.work / "summary.json")
            self.assertEqual(summary, {"items": 1, "accuracy": 1, "tool_rate": 1, "mean_calls": 1,
                                       "buckets": {"necessary": {"accuracy": 1, "n": 1}}})
            for threshold, expected in ((0.3, 1), (0.9, 0)):
                self.cli("behavior_metrics.py", "--benchmark", benchmark, "--rollout", rollout,
                         "--trace-root", moved, "--iou", threshold, "--out", "behavior.json")
                metrics = read_json(self.work / "behavior.json")["necessary"]
                self.assertEqual((metrics["n"], metrics["mean_calls"], metrics["recall"]), (1, 1, 1))
                self.assertEqual((metrics["first_crop_hit"], metrics["call_precision"]), (expected, expected))

            for explicit in (False, True):
                env = {"OPENAI_API_BASE": url + ("/wrong" if explicit else "/judge/v1"),
                       "OPENAI_API_KEY": "env-fixture", "JUDGE_MODEL": "environment judge"}
                flags = ["--api-base", url + "/judge/v1", "--api-key", "cli-fixture",
                         "--model", "command judge"] if explicit else []
                self.cli("judge_gpt.py", "--bench", benchmark, "--run", rollout, "--out", "judged.json",
                         "--workers", 2, *flags, env=env)
                self.assertEqual(read_json(self.work / "judged.json")[0]["gpt_correct"], True)
                path, header, payload = calls[-1]
                self.assertEqual(path, "/judge/v1/chat/completions")
                self.assertEqual(header, "Bearer " + ("cli-fixture" if explicit else "env-fixture"))
                self.assertEqual(payload["model"], "command judge" if explicit else "environment judge")
                prompt = payload["messages"][0]["content"]
                for expected in ("Question: Read the sign.", "Reference answer: OPEN", "Model answer: OPEN"):
                    self.assertIn(expected, prompt)

    def test_prompt_materialization(self):
        out = self.work / "generated set"
        self.cli("make_prompt_dirs.py", "--out", out)
        manifest = read_json(ROOT / "eval/prompt_robustness/manifest.json")
        for entry in manifest["prompts"]:
            generated = out / entry["id"]
            self.assertEqual((generated / "protocol.json").read_bytes(), (PROTOCOL / "protocol.json").read_bytes())
            prompt = (generated / read_json(generated / "protocol.json")["system_prompt_file"]).read_bytes()
            self.assertEqual(hashlib.sha256(prompt).hexdigest(), entry["sha256"])
            self.assertEqual(prompt, (ROOT / "eval/prompt_robustness" / entry["file"]).read_bytes())

        custom = self.work / "custom template"
        inputs = self.work / "custom prompts"
        custom.mkdir()
        inputs.mkdir()
        text = "Test custom prompt 汉字".encode()
        (inputs / "P7_heldout.txt").write_bytes(text)
        protocol = read_json(PROTOCOL / "protocol.json")
        protocol["system_prompt_file"] = "nested folder/custom prompt.txt"
        (custom / "protocol.json").write_text(json.dumps(protocol), encoding="utf-8")
        self.cli("make_prompt_dirs.py", "--out", out, "--base", custom, "--prompt-dir", inputs)
        self.assertEqual((out / "P7" / protocol["system_prompt_file"]).read_bytes(), text)
        self.assertEqual((custom / "protocol.json").read_bytes(), (out / "P7/protocol.json").read_bytes())
        protocol["system_prompt_file"] = "../outside.txt"
        (custom / "protocol.json").write_text(json.dumps(protocol), encoding="utf-8")
        self.cli("make_prompt_dirs.py", "--out", out, "--base", custom, "--prompt-dir", inputs, success=False)
        self.assertFalse((out / "outside.txt").exists())

    def test_paired_statistics(self):
        data = self.work / "paired runs"
        for model, prompt, scores in (("reference model", "P1", [1, 0]), ("new model", "P1", [1, 1, 0]),
                                      ("reference model", "P2", [0, 0]), ("new model", "P2", [1, 1, 0])):
            dest = data / model / prompt
            dest.mkdir(parents=True)
            write_rows(dest / "rollout.jsonl", [{"sample_id": i, "score": score} for i, score in enumerate(scores)])
        args = ["--root", data, "--base", "reference model", "--model", "new model", "--held-out", "P1,P2",
                "--boot", 50, "--seed", 17, "--out", "paired.json"]
        self.cli("prompt_robustness_stats.py", *args)
        result = read_json(self.work / "paired.json")
        self.assertEqual(result["per_prompt"], {"P1": {"n": 2, "effect": 0.5, "win": 1, "loss": 0, "tie": 1},
                                                "P2": {"n": 2, "effect": 1, "win": 2, "loss": 0, "tie": 0}})
        self.assertEqual((result["pairs"], result["pooled_effect"], result["bootstrap"], result["seed"]),
                         (4, 0.75, 50, 17))
        self.cli("prompt_robustness_stats.py", *args)
        self.assertEqual(read_json(self.work / "paired.json"), result)


if __name__ == "__main__":
    unittest.main()
