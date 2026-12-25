"""Assemble a private x64 runtime, stage the app, then compile the NSIS launcher."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from urllib.request import urlopen
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
VERSION = "3.12.10"
PY_SHA = "4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3"


def main():
    if sys.platform != "win32" or sys.version_info[:2] != (3, 12) or sys.maxsize < 2**32:
        raise SystemExit("Use Python 3.12 x64 on Windows.")
    compiler = shutil.which("makensis.exe")
    for key in ("ProgramFiles(x86)", "ProgramFiles"):
        candidate = Path(os.getenv(key, ".")) / "NSIS" / "makensis.exe"
        if not compiler and candidate.is_file():
            compiler = str(candidate)
    if not compiler:
        raise SystemExit("Install NSIS 3 or add makensis.exe to PATH.")
    subprocess.run([sys.executable, ROOT / "build-tools/models.py"], check=True)
    target = ROOT / "build/payload"
    if target.exists():
        shutil.rmtree(target)
    runtime = target / "runtime"
    runtime.mkdir(parents=True)
    (ROOT / "dist").mkdir(exist_ok=True)
    url = f"https://www.python.org/ftp/python/{VERSION}/python-{VERSION}-embed-amd64.zip"
    with tempfile.TemporaryDirectory() as temp:
        archive = Path(temp) / "python.zip"
        with urlopen(url, timeout=120) as source, archive.open("wb") as output:
            shutil.copyfileobj(source, output)
        with archive.open("rb") as source:
            if hashlib.file_digest(source, "sha256").hexdigest() != PY_SHA:
                raise SystemExit("Python download checksum failed.")
        with ZipFile(archive) as z:
            z.extractall(runtime)
    (runtime / "python312._pth").write_text("python312.zip\n.\nLib\\site-packages\n..\\app\n")
    packages = runtime / "Lib/site-packages"
    subprocess.run([sys.executable, "-m", "pip", "install", "--prefer-binary",
                    "--no-compile", "--target", packages, "-r", ROOT / "requirements.txt",
                    "msvc-runtime==14.51.36231"], check=True)
    for dll in packages.rglob("*.dll"):
        if dll.name.lower().startswith(("vcruntime140", "msvcp140", "concrt140")) and "-" not in dll.name:
            shutil.copy2(dll, runtime / dll.name)
    for name in ("msvcp140.dll", "msvcp140_1.dll", "vcruntime140.dll"):
        if not (runtime / name).is_file():
            raise SystemExit(f"Missing {name}. Check the msvc-runtime wheel layout.")
    shutil.copytree(ROOT / "app", target / "app", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    for line in (ROOT / "build-tools/models.sha256").read_text().splitlines():
        relative = line.split(maxsplit=1)[1]
        (target / relative).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / relative, target / relative)
    for name in ("VOSK-LICENSE.txt", "ABOUT.txt", "WHISPER-LICENSE.txt"):
        shutil.copy2(ROOT / name, target)
    subprocess.run([runtime / "python.exe", "-B", "-c",
                    "import server, playwright.sync_api, sherpa_onnx, vosk, piper, greenlet"], check=True)
    subprocess.run([compiler, "desktop.nsi"], cwd=ROOT / "build-tools", check=True)


if __name__ == "__main__":
    main()
