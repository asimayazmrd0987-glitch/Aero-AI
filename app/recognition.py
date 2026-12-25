"""English speech recognition on the local machine. No microphone recordings on disk."""

import array
import base64
import importlib.util
import json
import threading
import re
from difflib import SequenceMatcher
from pathlib import Path
import sys
from actions import parse

DIRECTORY = "vosk-model-small-en-us-0.15"
ROOT = (
    (
        Path(sys._MEIPASS)
        if getattr(sys, "frozen", False)
        else Path(__file__).resolve().parent.parent
    )
    / "models"
    / DIRECTORY
)
COMMANDS = [
    "open youtube",
    "open you tube",
    "launch youtube",
    "go to youtube",
    "open google chrome",
    "open chrome",
    "open notepad",
    "open note pad",
    "open calculator",
    "open documents",
    "open my documents",
    "open downloads",
    "open my downloads folder",
    "organize my downloads folder",
    "organize demo downloads",
    "open demo downloads",
    "undo demo downloads",
    "undo downloads",
    "open notepad and write a meeting agenda",
    "what time is it",
    "what is the time",
    "tell me the time",
    "what is the current time",
    "what is the date",
    "what is on my screen",
    "explain what is on my screen",
    "explain this error message",
    "hello aero",
    "hello arrow",
    "please",
    "hey aero",
    "hey arrow",
    "aero",
    "arrow",
    "right now",
    "[unk]",
]
_lock = threading.Lock()
_model = None


def installed():
    return (ROOT / "am/final.mdl").is_file() and importlib.util.find_spec(
        "vosk"
    ) is not None


def load():
    global _model
    if not installed():
        raise ValueError(
            "Reopen Aero-AI.exe, then restart Aero to enable the offline microphone."
        )
    if _model is None:
        import vosk

        vosk.SetLogLevel(-1)
        _model = vosk.Model(str(ROOT))
    return _model


def decode(model, data, restricted):
    import vosk

    rec = (
        vosk.KaldiRecognizer(model, 16000, json.dumps(COMMANDS))
        if restricted
        else vosk.KaldiRecognizer(model, 16000)
    )
    rec.SetWords(True)
    words = []
    for n in range(0, len(data), 8000):
        if rec.AcceptWaveform(data[n : n + 8000]):
            words.extend(json.loads(rec.Result()).get("result", []))
    words.extend(json.loads(rec.FinalResult()).get("result", []))
    return " ".join(w["word"] for w in words), sum(w["conf"] for w in words) / max(
        len(words), 1
    )


def decide(raw, score, phrase="", confidence=0):
    # A grammar may force unrelated speech into a command. Require agreement
    # or close phonetic wording before accepting a fixed command.
    key, arg = parse(raw)
    alternative, alt_arg = parse(phrase)

    def near_form(text):
        # Normalize similar sounds only when a second decoder supports the same action.
        text = re.sub(r"^(?:hey )?(?:aero|arrow) ", "", text.lower())
        text = re.sub(r"^oh (?:can|pen) ", "open ", text)
        text = re.sub(r"^open (?:no|know|note) (?:pad|pat|cat)$", "open notepad", text)
        text = re.sub(r"you (?:to|too|two|tube)$", "youtube", text)
        return text

    match = SequenceMatcher(None, near_form(raw), near_form(phrase)).ratio()
    if (
        raw
        and not re.search(r"\b(?:not|never|don'?t|stop|cancel|please no)\b", raw, re.I)
        and "[unk]" not in phrase
        and phrase
        and alternative != "chat"
        and (not alt_arg or alternative == "note")
    ):
        if key == alternative and (arg == alt_arg or key == "note"):
            score = max(score, confidence)
        elif key == "chat" and confidence >= 0.68:
            if match >= 0.67 or (
                raw.startswith("open ") and phrase.startswith("open ") and match > 0.5
            ):
                raw = phrase
                score = (
                    confidence
                    if (
                        match >= 0.78
                        and alternative
                        in {
                            "youtube",
                            "time",
                            "date",
                            "notepad",
                            "chrome",
                            "calculator",
                            "documents",
                            "note",
                        }
                    )
                    else 0.49
                )
    raw = re.sub(r"\byou ?tube\b", "YouTube", raw, flags=re.I)
    if not raw:
        raise ValueError(
            "Audio was received but no words were clear. Speak closer or choose another input in Settings."
        )
    key, arg = parse(raw)
    # Never send an uncertain dictation to a search engine.
    review = (
        (
            key == "chat"
            and raw.lower().startswith(
                ("open ", "launch ", "start ", "organize ", "undo ")
            )
        )
        or score < 0.62
        or key == "google"
        or (key == "youtube" and bool(arg))
    )
    return {"heard": raw, "confidence": score, "review": review}


def recognize(encoded):
    if not isinstance(encoded, str) or len(encoded) > 1000000:
        raise ValueError("Invalid microphone sample.")
    raw = base64.b64decode(encoded, validate=True)
    if len(raw) < 3200 or len(raw) % 2 or len(raw) > 672000:
        raise ValueError("Audio is too short or too long. Try again.")
    samples = array.array("h", raw)
    if max(map(abs, samples)) < 90:
        raise ValueError(
            "No audible signal. Check your input device and Windows microphone volume."
        )
    with _lock:
        try:
            model = load()
            raw_text, score = decode(model, raw, False)
            suggestion = (
                decode(model, raw, True)
                if 1 <= len(raw_text.split()) <= 12
                else ("", 0)
            )
        except Exception as exc:
            raise ValueError(
                "Offline recognizer failed. Reopen Aero-AI.exe or choose Windows Speech in Settings."
            ) from exc
    return decide(raw_text, score, *suggestion)

_vosk_recognize=recognize
_whisper=None
_speech_lock=threading.Lock()
def whisper(raw):
    global _whisper
    import sherpa_onnx, numpy as np
    root=ROOT.parent/'whisper'
    with _speech_lock:
        if _whisper is None:
            _whisper=sherpa_onnx.OfflineRecognizer.from_whisper(
                encoder=str(root/'tiny.en-encoder.int8.onnx'),decoder=str(root/'tiny.en-decoder.int8.onnx'),
                tokens=str(root/'tiny.en-tokens.txt'),num_threads=3)
        stream=_whisper.create_stream()
        stream.accept_waveform(16000,np.frombuffer(raw,dtype='<i2').astype('float32')/32768)
        _whisper.decode_stream(stream)
        return stream.result.text.strip().lstrip('- ').rstrip('.,!? ')

def recognize(encoded):
    import agent
    if not isinstance(encoded,str) or len(encoded)>1000000:raise ValueError("Invalid audio")
    data=base64.b64decode(encoded,validate=True)
    if not 3200<=len(data)<=672000 or len(data)%2:raise ValueError("Invalid microphone length")
    if max(map(abs,array.array('h',data)))<90:raise ValueError("No audible signal. Check your microphone.")
    try:v=_vosk_recognize(encoded)
    except Exception:v=None
    try:w=whisper(data)
    except Exception:
        if not v:raise ValueError("Recognition unavailable. Try Windows Speech.")
        v.update(review=True,engine="Vosk fallback")
        return v
    if not w or w.lower() in ('[blank_audio]','[music]','[silence]'):
        if v:return dict(v,review=True)
        raise ValueError("I couldn't hear a clear command. Try again.")
    clean=agent.clean(w)
    agrees=v and agent.clean(v['heard']).casefold()==clean.casefold()
    if v and not agrees and parse(v['heard'])[0] in ('time','youtube','chrome','notepad','calculator') and parse(clean)[0]=='chat' and re.fullmatch(r'open you (two|too|to)|open no cat|wif[e]? is the time',clean,re.I):
        if v['heard']=='what is the time':return v
        return dict(v,review=True)
    review=not agrees or v['review'] or parse(clean)[0] in ('google','note') or bool(re.search(r'\b(channel|drive|partition|folder|search|find|chain old)\b',w,re.I))
    return dict(heard=w,review=bool(review),confidence=v['confidence'] if agrees else 0.5,engine='Whisper')
