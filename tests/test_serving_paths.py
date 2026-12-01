"""Exercise the public inference and SR entry points without neural inference or downloads."""

import base64
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from PIL import Image


REPO = Path(__file__).resolve().parents[1]
PROTOCOL = REPO / "protocols/zoom_sr_v1_2_2_natural_causal_tool_turn"
ARGUMENTS = {"image_idx": 0, "bbox_2d": [250, 250, 750, 750]}
SCALES = (2, 4, 8)
FILES = [f"RealESRGAN_x{s}.pth" for s in SCALES]


def decode_size(data_url):
    with Image.open(io.BytesIO(base64.b64decode(data_url.split(",", 1)[1]))) as image:
        return image.size


class FixtureHandler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def send_json(self, content):
        blob = json.dumps(content).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(blob)))
        self.end_headers()
        self.wfile.write(blob)

    def do_GET(self):
        self.server.received.append((self.path, None))
        self.send_json({"ok": True})

    def do_POST(self):
        payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.received.append((self.path, payload))
        if self.path.endswith("/chat/completions"):
            if len(payload["messages"]) == 2:
                message = {"tool_calls": [{"id": "call_1", "type": "function", "function": {
                    "name": "zoom_and_super_resolve", "arguments": json.dumps(ARGUMENTS)}}]}
            else:
                message = {"content": json.dumps({"action": "answer", "answer": "<answer>fixture</answer>"})}
            self.send_json({"choices": [{"message": message}]})
            return
        width, height = decode_size(payload["image"])
        scale = payload["scale"]
        result_size = (width * scale, height * scale)
        buffer = io.BytesIO()
        Image.new("RGB", result_size).save(buffer, "PNG")
        data = base64.b64encode(buffer.getvalue()).decode()
        self.send_json({"ok": True, "result": {"image": "data:image/png;base64," + data,
                       "width": result_size[0], "height": result_size[1], "scale": scale}})


class ServingPaths(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="zoom serving ")
        self.addCleanup(self.temp.cleanup)
        self.cwd = Path(self.temp.name)
        self.bin = self.cwd / "fake tools"
        self.bin.mkdir()
        self.capture = self.cwd / "captured.json"

    def run_cli(self, *argv, env=None, expected=0):
        child_env = os.environ.copy()
        for key in ("MODEL", "ADAPTER", "SR_MODEL_DIR", "REALESRGAN_DIR", "SR_WEIGHTS_BASE_URL",
                    "PYTHONPATH", "DTYPE", "DEVICE", "HOST", "PORT", "MAX_CONCURRENCY"):
            child_env.pop(key, None)
        child_env.update({"PATH": str(self.bin) + os.pathsep + child_env["PATH"],
                          "CAPTURE": str(self.capture), "PYTHONDONTWRITEBYTECODE": "1",
                          "PYTHON_BIN": sys.executable, "NO_PROXY": "127.0.0.1",
                          "no_proxy": "127.0.0.1", **(env or {})})
        result = subprocess.run(argv, cwd=self.cwd, env=child_env, capture_output=True,
                                text=True, timeout=45)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result

    def executable(self, name, body):
        p = self.bin / name
        p.write_text("#!" + sys.executable + "\n" + body)
        p.chmod(0o755)

    def start_http(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), FixtureHandler)
        server.received = []
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        self.addCleanup(server.server_close)
        self.addCleanup(worker.join)
        self.addCleanup(server.shutdown)
        return f"http://127.0.0.1:{server.server_port}", server.received

    def test_vllm_launcher_forwards_model_adapter_rank_and_limits(self):
        self.executable("vllm", """
import json, os, sys
from pathlib import Path
Path(os.environ['CAPTURE']).write_text(json.dumps([sys.argv[1:], os.environ['CUDA_VISIBLE_DEVICES']]))
""")
        env = {"MODEL": "model with spaces", "SERVED_NAME": "test-model", "TP": "2", "PORT": "8273",
               "MAX_LEN": "2048", "MAX_NUM_SEQS": "7", "GPU_MEM": "0.72", "MAX_IMAGES": "13",
               "CUDA_VISIBLE_DEVICES": "3,5", "MAX_LORA_RANK": "32"}
        for adapter in ("", "adapter with spaces"):
            with self.subTest(adapter=adapter):
                self.run_cli("bash", REPO / "inference/serve_vllm.sh", env={**env, "ADAPTER": adapter})
                argv, devices = json.loads(self.capture.read_text())
                self.assertEqual(devices, "3,5")
                expected = ["serve", "model with spaces", "--served-model-name", "test-model", "--port", "8273",
                            "--tensor-parallel-size", "2", "--dtype", "bfloat16", "--gpu-memory-utilization",
                            "0.72", "--max-model-len", "2048", "--max-num-seqs", "7", "--limit-mm-per-prompt",
                            '{"image": 13}', "--trust-remote-code"]
                if adapter:
                    expected += ["--enable-lora", "--max-lora-rank", "32", "--lora-modules", "test-model=" + adapter]
                self.assertEqual(argv, expected + ["--enable-auto-tool-choice", "--tool-call-parser", "hermes"])

    def test_downloader_routes_files_and_preserves_existing_weights(self):
        self.executable("curl", """
import json, os, sys
from pathlib import Path
with open(os.environ['CAPTURE'], 'a') as output:
    print(json.dumps(sys.argv[1:]), file=output)
Path(sys.argv[sys.argv.index('-o') + 1]).write_text('download fixture')
if os.environ.get('FAIL_CURL'):
    sys.exit(22)
""")
        env = {"SR_MODEL_DIR": "primary weights", "REALESRGAN_DIR": "fallback weights",
               "SR_WEIGHTS_BASE_URL": "https://mirror.invalid/versions/test/"}
        for args, extra_env, directory in [([], {"SR_MODEL_DIR": ""}, "fallback weights"),
                                           ([], {}, "primary weights"),
                                           (["explicit weights"], {}, "explicit weights")]:
            with self.subTest(directory=directory):
                dest = self.cwd / directory
                dest.mkdir()
                (dest / FILES[1]).write_text("original")
                self.capture.write_text("")
                self.run_cli("bash", REPO / "scripts/download_sr_weights.sh", *args, env={**env, **extra_env})
                self.assertEqual(sorted(p.name for p in dest.iterdir()), FILES)
                self.assertEqual((dest / FILES[1]).read_text(), "original")
                calls = [json.loads(line) for line in self.capture.read_text().splitlines()]
                self.assertEqual([c[1] for c in calls], ["https://mirror.invalid/versions/test/" + name
                                                        for name in (FILES[0], FILES[2])])
                self.assertTrue(all(c[0] == "-fL" for c in calls))
                self.assertTrue(all((self.cwd / c[3]).parent == dest for c in calls))
        self.run_cli("bash", REPO / "scripts/download_sr_weights.sh", "failed fetch",
                     env={**env, "FAIL_CURL": "1"}, expected=22)
        self.assertEqual(list((self.cwd / "failed fetch").iterdir()), [])

        scripts_dir = self.cwd / "another checkout/scripts"
        scripts_dir.mkdir(parents=True)
        script = scripts_dir / "download_sr_weights.sh"
        shutil.copy(REPO / "scripts/download_sr_weights.sh", script)
        self.capture.write_text("")
        self.run_cli("bash", script)
        urls = [json.loads(line)[1] for line in self.capture.read_text().splitlines()]
        pinned = ("https://huggingface.co/ai-forever/Real-ESRGAN/resolve/"
                  "8110204ebf8d25c031b66c26c2d1098aa831157e/")
        self.assertEqual(urls, [pinned + n for n in FILES])
        default_dest = scripts_dir.parent / "weights/RealESRGAN"
        self.assertEqual(sorted(p.name for p in default_dest.iterdir()), FILES)

    def test_startup_flags_reach_uvicorn_and_all_model_loads(self):
        # The real launcher, parser, app factory, startup hook and weight loader run.
        # Stub only Uvicorn's event loop, deserialization and the neural networks.
        (self.bin / "uvicorn.py").write_text("""
import json, os
from pathlib import Path

def run(app, host, port, **kwargs):
    from sr_server import wrapper
    loads, models = [], []
    def load(path, *, map_location, weights_only):
        loads.append([str(path), map_location, weights_only])
        return {'source': path.name}
    class Model:
        def __init__(self, scale):
            self.events = [scale]
            models.append(self.events)
        def load_state_dict(self, state, strict):
            self.events.extend([state['source'], strict])
        def eval(self): pass
        def to(self, device): self.events.append(device)
        def half(self): self.events.append('half')
    wrapper.torch.load = load
    wrapper.RRDBNet = Model
    for startup in app.router.on_startup:
        startup()
    routes = {route.path: route.endpoint for route in app.routes}
    out = [host, port, routes['/config'](), routes['/health']().model_dump(), loads, models]
    Path(os.environ['CAPTURE']).write_text(json.dumps(out))
""")
        env = {"PYTHONPATH": str(self.bin), "HOST": "127.0.0.7", "PORT": "8872", "DTYPE": "fp16",
               "DEVICE": "cpu", "MAX_CONCURRENCY": "2", "LOG_JSONL": "env logs/sr.jsonl",
               "SR_MODEL_DIR": "primary weights", "REALESRGAN_DIR": "fallback weights"}
        dest = self.cwd / "CLI weights"
        dest.mkdir()
        for name in FILES:
            (dest / name).touch()
        self.run_cli("bash", REPO / "tool_servers/sr/start.sh", "--model-dir", dest.name,
                     "--host", "127.0.0.9", "--port", "8894", "--device", "cpu", "--dtype", "fp32",
                     "--max-concurrency", "3", "--max-queue-size", "5", "--max-input-side", "128",
                     "--log-jsonl", "CLI logs/sr.jsonl", "--eager-load", env=env)
        host, port, config, health, loads, models = json.loads(self.capture.read_text())
        self.assertEqual([host, port], ["127.0.0.9", 8894])
        self.assertEqual(config, {"model_dir": str(dest), "device": "cpu", "dtype": "fp32",
                         "half": False, "max_concurrency": 3, "max_queue_size": 5, "max_input_side": 128,
                         "log_jsonl": str(self.cwd / "CLI logs/sr.jsonl"),
                         "weight_files": {str(s): str(dest / n) for s, n in zip(SCALES, FILES)}})
        self.assertTrue(health["loaded"])
        self.assertEqual(health["scales"], list(SCALES))
        self.assertEqual(loads, [[str(dest / n), "cpu", True] for n in FILES])
        self.assertEqual(models, [[s, n, True, "cpu"] for s, n in zip(SCALES, FILES)])

        for excluded, weight_dir in [((), self.cwd / env["SR_MODEL_DIR"]),
                                     (("SR_MODEL_DIR",), self.cwd / env["REALESRGAN_DIR"]),
                                     (("SR_MODEL_DIR", "REALESRGAN_DIR"), REPO / "weights/RealESRGAN")]:
            with self.subTest(weight_dir=weight_dir):
                self.run_cli("bash", REPO / "tool_servers/sr/start.sh",
                             env={k: v for k, v in env.items() if k not in excluded})
                host, port, config, health, loads, models = json.loads(self.capture.read_text())
                self.assertEqual([host, port, config["model_dir"], config["max_concurrency"]],
                                 [env["HOST"], int(env["PORT"]), str(weight_dir), 2])
                self.assertEqual(config["log_jsonl"], str(self.cwd / env["LOG_JSONL"]))
                self.assertTrue(config["half"])
                self.assertFalse(health["loaded"])
                self.assertEqual([loads, models], [[], []])

    def test_demo_protocol_and_override_reach_http_and_trace(self):
        base_url, received = self.start_http()
        protocol_dir = self.cwd / "protocol copy"
        shutil.copytree(PROTOCOL, protocol_dir)
        protocol = json.loads((protocol_dir / "protocol.json").read_text())
        protocol["executor"]["sr_endpoint"] = base_url + "/protocol-sr"
        protocol["system_prompt_file"] = "selected prompt.txt"
        (protocol_dir / "selected prompt.txt").write_text("prompt fixture")
        (protocol_dir / "protocol.json").write_text(json.dumps(protocol))
        image = self.cwd / "source image.png"
        Image.new("RGB", (128, 96), "green").save(image)
        for extra, selected in [([], "/protocol-sr"), (["--sr-url", base_url + "/explicit-sr"], "/explicit-sr")]:
            with self.subTest(selected=selected):
                received.clear()
                result = self.run_cli(sys.executable, REPO / "inference/run_demo.py",
                             "--image", image.name, "--question", "fixture question?", "--model", "fixture model",
                             "--protocol", protocol_dir.name, "--output-dir", "demo result",
                             "--base-url", base_url + "/custom/v1/", "--max-turns", "2",
                             "--max-new-tokens", "73", *extra)
                self.assertIn("answer: fixture", result.stdout)
                self.assertEqual([path for path, _ in received],
                                 ["/custom/v1/chat/completions", selected, "/custom/v1/chat/completions"])
                first, sr, second = [body for _, body in received]
                for chat in (first, second):
                    self.assertEqual([chat["model"], chat["max_tokens"], chat["tools"]],
                                     ["fixture model", 73, [protocol["tool"]]])
                self.assertEqual(first["messages"][0]["content"], "prompt fixture")
                self.assertEqual(first["messages"][1]["content"][0]["text"], "fixture question?")
                self.assertEqual(decode_size(first["messages"][1]["content"][1]["image_url"]["url"]), (128, 96))
                self.assertEqual([sr["method"], sr["out_format"], sr["scale"], decode_size(sr["image"])],
                                 [protocol["executor"]["sr_method"], protocol["executor"]["sr_out_format"], 4, (64, 48)])
                observation, raw, enhanced = second["messages"][-1]["content"]
                self.assertEqual(json.loads(observation["text"])["bbox_pixel"], [32, 24, 96, 72])
                self.assertEqual(decode_size(raw["image_url"]["url"]), (64, 48))
                self.assertEqual(decode_size(enhanced["image_url"]["url"]), (256, 192))
                output = self.cwd / "demo result"
                self.assertEqual(len(list(output.glob("*.png"))), 2)
                trace = json.loads((output / "trace.json").read_text())
                self.assertEqual(trace["messages"], second["messages"])
                self.assertEqual(trace["terminal"]["action"], "answer")

        reached_limit = self.run_cli(sys.executable, REPO / "inference/run_demo.py", "--image", image.name,
                         "--question", "limit?", "--protocol", protocol_dir.name, "--output-dir", "limited demo",
                         "--base-url", base_url, "--max-turns", "1", expected=1)
        self.assertIn("max turns reached", reached_limit.stdout)

    def test_standalone_executor_protocol_file_default_and_overrides(self):
        base_url, received = self.start_http()
        image = self.cwd / "input image.png"
        Image.new("RGB", (512, 512)).save(image)
        args = [sys.executable, REPO / "inference/zoom_sr_executor.py", "--image", image.name,
                "--output-dir", "executor crop"]
        output = json.loads(self.run_cli(*args, "--arguments", json.dumps(ARGUMENTS)).stdout)
        self.assertEqual(output["observation"]["sr"]["scale"], 1)
        self.assertEqual(output["visible_image_paths"][0], str(image))
        self.assertEqual(Path(output["image_paths"][0]).parent, self.cwd / "executor crop")
        protocol = json.loads((PROTOCOL / "protocol.json").read_text())
        protocol["executor"]["sr_endpoint"] = base_url + "/from-file"
        protocol["executor"]["max_zoom_calls"] = 2
        config = self.cwd / "selected protocol.json"
        config.write_text(json.dumps(protocol))
        small = {"image_idx": 0, "bbox_2d": [0, 0, 100, 100]}
        for extra, selected in [([], "/from-file"), (["--sr-url", base_url + "/from-cli"], "/from-cli")]:
            with self.subTest(selected=selected):
                received.clear()
                output = json.loads(self.run_cli(*args, "--protocol", config.name, "--arguments",
                                                 json.dumps(small), *extra).stdout)
                self.assertEqual([p for p, _ in received], [selected])
                self.assertEqual(output["observation"]["remaining_zoom_calls"], 1)
                self.assertEqual(output["observation"]["sr"]["scale"], 4)

    def test_smoke_client_accepts_external_image_and_paths(self):
        base_url, received = self.start_http()
        image = self.cwd / "image for smoke.png"
        Image.new("RGB", (64, 48)).save(image)
        self.run_cli(sys.executable, REPO / "tool_servers/sr/smoke.py", "--image", image.name,
                     "--url", base_url + "/service/", "--crop", "1,2,23,17", "--scale", "2",
                     "--out-dir", "smoke result")
        self.assertEqual([p for p, _ in received], ["/service/health", "/service/v1/sr/upscale"])
        payload = received[1][1]
        self.assertEqual(decode_size(payload["image"]), (22, 15))
        self.assertEqual(payload["scale"], 2)
        self.assertNotIn("method", payload)
        paths = self.cwd / "smoke result"
        self.assertEqual(sorted(p.name for p in paths.iterdir()), ["crop_22x15.png", "sr_x2_44x30.png"])
        missing = self.run_cli(sys.executable, REPO / "tool_servers/sr/smoke.py", expected=2)
        self.assertIn("--image", missing.stderr)


if __name__ == "__main__":
    unittest.main()
