"""Local sentence synthesis. Audio is produced in memory and never saved."""

import hashlib
import io
import sys
import threading
import wave
from pathlib import Path
from urllib.request import urlopen

BASE = (
    Path(sys._MEIPASS)
    if getattr(sys, "frozen", False)
    else Path(__file__).resolve().parent.parent
) / "models"
MODEL = "en_US-ljspeech-medium.onnx"
URL = (
    "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/ljspeech/medium/"
)
DIGESTS = {
    MODEL: "6f52a751e2349abe7a76735eb09dc1875298c77ea2342ffd2fef79ff81b87f22",
    MODEL + ".json": "141d612cc0a95ed7efc1ca936b845c2364967f2e9217c5dbfcf69fc4d6c65860",
}
_lock = threading.RLock()
_engine = None
_stopping = threading.Event()


def verified(path):
    if not path.is_file():
        return False
    sha = hashlib.sha256()
    with path.open("rb") as src:
        for block in iter(lambda: src.read(1024 * 1024), b""):
            sha.update(block)
    return sha.hexdigest() == DIGESTS[path.name.removesuffix(".part")]


def install():
    BASE.mkdir(exist_ok=True)
    for filename in DIGESTS:
        dest = BASE / filename
        if verified(dest):
            continue
        part = BASE / (filename + ".part")
        print("Downloading", filename, flush=True)
        try:
            with urlopen(URL + filename, timeout=120) as src, part.open("wb") as out:
                for block in iter(lambda: src.read(1024 * 512), b""):
                    out.write(block)
            if not verified(part):
                raise ValueError("Voice integrity check failed. No model installed.")
            part.replace(dest)
        finally:
            part.unlink(missing_ok=True)
    engine()
    print("Neural voice loaded successfully. Start Aero again.")


def installed():
    return all((BASE / f).is_file() for f in DIGESTS)


def engine():
    global _engine
    with _lock:
        if _engine is None:
            if not all(verified(BASE / f) for f in DIGESTS):
                raise ValueError(
                    "Reopen Aero-AI.exe to install or repair the neural voice."
                )
            from piper import PiperVoice

            _engine = PiperVoice.load(str(BASE / MODEL), use_cuda=False)
        return _engine


def shutdown():
    """Wait for active native inference before the Python process exits."""
    _stopping.set()
    with _lock:
        pass


def synthesize(text, rate):
    if not 0.75 <= rate <= 1.35:
        raise ValueError("Invalid speaking speed.")
    try:
        with _lock:
            if _stopping.is_set():
                raise ValueError("Shutting down")
            voice = engine()
            from piper import SynthesisConfig

            buffer = io.BytesIO()
            with wave.open(buffer, "wb") as out:
                voice.synthesize_wav(
                    text, out, syn_config=SynthesisConfig(length_scale=1 / rate)
                )
            if len(buffer.getvalue()) <= 44:
                raise ValueError("Empty speech.")
            return buffer.getvalue()
    except Exception as exc:
        raise ValueError(
            "Neural voice unavailable. Reopen Aero-AI.exe and restart Aero."
        ) from exc


if __name__ == "__main__":
    install()
