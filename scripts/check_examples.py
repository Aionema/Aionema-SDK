"""Exercise every bundled example through the SDK CLI, offline."""

from pathlib import Path
import json
import subprocess
import sys
import tempfile

from export_fixtures import EXAMPLES, ROOT, pack


def main():
    with tempfile.TemporaryDirectory(prefix="aionema-sdk-") as temp:
        scratch = Path(temp)
        wheels = scratch / "wheels"
        subprocess.run([sys.executable, "-I", "-B", str(ROOT / "examples/compass/build_wheels.py"),
                        str(wheels)], check=True)
        for name in EXAMPLES:
            package = scratch / f"{name}.aionema-plugin"
            package.write_bytes(pack(name))

            def command(action, *args):
                return subprocess.check_output([sys.executable, "-B", "-S", "-m", "aionema_plugin", action,
                                                str(package), *args], cwd=ROOT, timeout=60)

            info = json.loads(command("inspect"))
            components = info["manifest"]["components"]
            for entry in components:
                kind = entry["kind"]
                flags = ["--kind", kind, "--name", entry["name"]]
                if kind in ("filter_recall", "filter_learning"):
                    flags += ["--candidates", "[]"]
                elif kind == "filter_history":
                    flags += ["--roles", '["assistant","user"]']
                elif kind == "delivery_recorded":
                    flags += ["--status", "delivered"]
                elif "parameters" in entry:
                    flags += ["--arguments", json.dumps(entry.get("argument_example", {}))]
                elif name == "sparkline":
                    flags += ["--text", "4 7 6 12 10 16", "--image-out", str(scratch / "chart.png")]
                elif name == "compass":
                    flags += ["--text", "45", "--wheelhouse", str(wheels)]
                elif name == "catchup":
                    flags += ["--history", '[{"role":"user","text":"Seven at the bridge?"}]']
                else:
                    flags += ["--text", "Mira"]
                response = json.loads(command("run", *flags))
                if response["protocol"] != info["runtime"]["protocol"]:
                    raise ValueError(f"protocol mismatch in {name}")
                print(f"{info['manifest']['id']} · {kind} · {entry['name']} OK")


if __name__ == "__main__":
    main()
