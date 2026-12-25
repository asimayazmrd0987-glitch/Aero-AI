"""Populate only the speech files identified by the Aero 2 release manifest."""
from pathlib import Path
from urllib.request import urlopen
import hashlib
import shutil
import tarfile
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
WHISPER = "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-whisper-tiny.en.tar.bz2"
VOSK = "https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip"
PIPER = "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/ljspeech/medium/"


def digest(path):
    with path.open("rb") as src:
        return hashlib.file_digest(src, "sha256").hexdigest()


def download(url, destination):
    print("Downloading", url, flush=True)
    with urlopen(url, timeout=180) as source, destination.open("wb") as target:
        shutil.copyfileobj(source, target)


def install():
    groups = {}
    manifest = Path(__file__).with_name("models.sha256")
    for line in manifest.read_text().splitlines():
        expected, name = line.split(maxsplit=1)
        dest = ROOT / name
        if dest.is_file() and digest(dest) == expected:
            continue
        if name == "models/whisper/LICENSE.txt":
            source = ROOT / "WHISPER-LICENSE.txt"
            if digest(source) != expected:
                raise ValueError("Whisper license checksum mismatch")
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, dest)
            continue
        url = WHISPER if "/whisper/" in name else VOSK if "/vosk-" in name else PIPER + dest.name
        groups.setdefault(url, []).append((dest, expected))
    (ROOT / "models").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ROOT / "models") as folder:
        archive = Path(folder) / "download"
        for url, entries in groups.items():
            download(url, archive)
            for dest, expected in entries:
                part = Path(folder) / "staged"
                if url == WHISPER:
                    with tarfile.open(archive, "r:bz2") as z:
                        member = z.getmember("sherpa-onnx-whisper-tiny.en/" + dest.name)
                        if not member.isfile():
                            raise ValueError("Unexpected archive member")
                        with z.extractfile(member) as src, part.open("wb") as out:
                            shutil.copyfileobj(src, out)
                elif url == VOSK:
                    with zipfile.ZipFile(archive) as z:
                        with z.open(dest.relative_to(ROOT / "models").as_posix()) as src, part.open("wb") as out:
                            shutil.copyfileobj(src, out)
                else:
                    archive.replace(part)
                if digest(part) != expected:
                    raise ValueError(f"Checksum mismatch for {dest.name}. No replacement made.")
                dest.parent.mkdir(parents=True, exist_ok=True)
                part.replace(dest)
    print("Speech files verified.")


if __name__ == "__main__":
    install()
