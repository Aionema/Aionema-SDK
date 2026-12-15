"""Build the SDK with the standard library, from a checkout or source distribution."""

import argparse
import base64
import csv
import gzip
import hashlib
import io
from pathlib import Path
import tarfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from aionema_plugin import __version__

ROOT = Path(__file__).resolve().parent
DIST = f"aionema_plugin-{__version__}"
INFO = f"{DIST}.dist-info"
REPO = "https://github.com/Aionema/Aionema-SDK"
MODULES = ("__init__.py", "__main__.py", "dependencies.py", "py.typed")


def metadata():
    header = (
        "Metadata-Version: 2.4\nName: aionema-plugin\n"
        f"Version: {__version__}\nRequires-Python: >=3.10\n"
        "License-Expression: AGPL-3.0-only\nLicense-File: LICENSE\n"
        "Summary: Python SDK, simulator and packager for Aionema plugins\n"
        f"Project-URL: Source, {REPO}\nProject-URL: Documentation, {REPO}/tree/main/docs\n"
        f"Project-URL: Issues, {REPO}/issues\nDescription-Content-Type: text/markdown\n\n"
    )
    return (header + (ROOT / "README.md").read_text(encoding="utf-8")).encode("utf-8")


def _wheel(directory, editable):
    filename = f"{DIST}-py3-none-any.whl"
    records = io.StringIO(newline="")
    writer = csv.writer(records, lineterminator="\n")
    with ZipFile(Path(directory) / filename, "w") as archive:
        def add(name, data, record=True):
            info = ZipInfo(name, date_time=(2020, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=9)
            if record:
                digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=")
                writer.writerow([name, "sha256=" + digest.decode("ascii"), len(data)])

        if editable:
            if "\n" in str(ROOT) or "\r" in str(ROOT):
                raise ValueError("the editable source path must fit on one line")
            add("aionema_plugin.pth", (str(ROOT) + "\n").encode())
        else:
            for module in MODULES:
                name = f"aionema_plugin/{module}"
                add(name, (ROOT / name).read_bytes())
        add(f"{INFO}/licenses/LICENSE", (ROOT / "LICENSE").read_bytes())
        add(f"{INFO}/METADATA", metadata())
        add(f"{INFO}/entry_points.txt", b"[console_scripts]\naionema-plugin = aionema_plugin.__main__:main\n")
        add(f"{INFO}/WHEEL", b"Wheel-Version: 1.0\nGenerator: Aionema SDK\nRoot-Is-Purelib: true\nTag: py3-none-any\n")
        writer.writerow([f"{INFO}/RECORD", "", ""])
        add(f"{INFO}/RECORD", records.getvalue().encode(), record=False)
    return filename


def build_wheel(wheel_directory, config_settings=None, metadata_directory=None):
    return _wheel(wheel_directory, False)


def build_editable(wheel_directory, config_settings=None, metadata_directory=None):
    return _wheel(wheel_directory, True)


def build_sdist(sdist_directory, config_settings=None):
    filename = f"{DIST}.tar.gz"
    files = {"LICENSE", "pyproject.toml", "build_sdk.py", "README.md", "README.en.md",
             "README.zh-CN.md", "assets/aionema.svg", "tests/test_sdk.py"}
    files.update(f"aionema_plugin/{name}" for name in MODULES)
    files.update(str(path.relative_to(ROOT).as_posix()) for path in (ROOT / "docs").glob("*.md"))
    examples = ("starlight", "hooks", "filters", "units", "compass", "catchup", "fieldnote", "sparkline", "observer")
    files.update(f"examples/{name}/{entry}" for name in examples for entry in ("manifest.json", "plugin.py"))
    files.add("examples/compass/build_wheels.py")
    files.update(f"scripts/{name}" for name in ("check_examples.py", "export_fixtures.py"))
    with (Path(sdist_directory) / filename).open("wb") as file, \
            gzip.GzipFile(filename="", fileobj=file, mode="wb", mtime=0) as compressed, \
            tarfile.open(fileobj=compressed, mode="w") as archive:
        for name in sorted(files | {"PKG-INFO"}):
            source = ROOT / name
            if source.is_symlink() or not source.resolve().is_relative_to(ROOT):
                raise ValueError(f"source file outside the SDK tree: {name}")
            data = metadata() if name == "PKG-INFO" else source.read_bytes()
            info = tarfile.TarInfo(f"{DIST}/{name}")
            info.size = len(data)
            info.mode = 0o644
            archive.addfile(info, io.BytesIO(data))
    return filename


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("dist"))
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    records = []
    for build in (build_wheel, build_sdist):
        name = build(args.out)
        digest = hashlib.sha256((args.out / name).read_bytes()).hexdigest()
        records.append(f"{digest}  {name}\n")
        print(args.out / name)
    (args.out / "SHA256SUMS").write_text("".join(records), encoding="utf-8", newline="\n")
