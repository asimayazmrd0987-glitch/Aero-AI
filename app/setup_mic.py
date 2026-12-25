"""Download and validate the English acoustic model for a source-only checkout."""

import hashlib
import tempfile
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile
import recognition


def install():
    root = recognition.ROOT
    if not (root / "am/final.mdl").is_file():
        root.parent.mkdir(exist_ok=True, parents=True)
        print("Downloading offline English recognition data (about 40 MB)...")
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / "english.zip"
            digest = hashlib.sha256()
            with (
                urlopen(
                    "https://alphacephei.com/vosk/models/" + root.name + ".zip",
                    timeout=120,
                ) as src,
                archive.open("wb") as dst,
            ):
                for chunk in iter(lambda: src.read(512 * 1024), b""):
                    digest.update(chunk)
                    dst.write(chunk)
            if (
                digest.hexdigest()
                != "30f26242c4eb449f948e42cb302dd7a686cb29a3423a8367f99ff41780942498"
            ):
                raise ValueError("Recognition model checksum failed.")
            with ZipFile(archive) as z:
                z.extractall(root.parent)
    recognition.load()
    print("Vosk offline recognition loaded.")


if __name__ == "__main__":
    install()
