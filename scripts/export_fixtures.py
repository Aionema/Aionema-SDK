"""Write public, synthetic contract fixtures for the host's offline tests."""

import argparse
from pathlib import Path
import shutil
import subprocess
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ("catchup", "compass", "fieldnote", "filters", "hooks", "observer", "sparkline", "starlight", "units")


def pack(name):
    """Use the exact CLI format and keep the original entry source."""
    import tempfile
    with tempfile.TemporaryDirectory() as temp:
        destination = Path(temp) / "fixture.aionema-plugin"
        subprocess.run([sys.executable, "-B", "-S", "-m", "aionema_plugin", "pack", "examples/" + name,
                        "-o", str(destination)], check=True, stdout=subprocess.DEVNULL, cwd=ROOT)
        return destination.read_bytes()


def export(directory):
    directory.mkdir()
    raw = pack("starlight")
    (directory / "starlight.aionema-plugin").write_bytes(raw)
    runtime = json.loads(raw)["runtime"]
    # Every fixture uses the same worker. Keep its source only in the built-in
    # package and reconstruct the other eight inputs at test time.
    samples = {}
    for name in EXAMPLES:
        if name != "starlight":
            bundle = json.loads(pack(name))
            if bundle.pop("runtime") != runtime:
                raise ValueError(f"{name} has a different runtime")
            samples[name] = bundle
    fixtures = {"runtime_sha256": runtime["sha256"], "examples": samples}
    (directory / "examples.json").write_text(json.dumps(fixtures, ensure_ascii=False, indent=2) + "\n",
                                              encoding="utf-8", newline="\n")
    shutil.copyfile(ROOT / "examples/compass/build_wheels.py", directory / "build_wheels.py")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="new directory for the host fixtures")
    export(parser.parse_args().directory)
