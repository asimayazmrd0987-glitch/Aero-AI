"""Optional local AI. Download only when the user chooses a model."""
import hashlib, json, os, shutil, subprocess, tempfile, threading, time, urllib.request, zipfile
from pathlib import Path

BASE = Path(os.getenv("LOCALAPPDATA",str(Path.home()))) / "AeroAI"
PORTABLE = BASE / "engine-0.40.26"
URL = "https://github.com/ollama/ollama/releases/download/v0.40.26/ollama-windows-amd64.zip"
DIGEST = "29af00634c3e9122d0c48bc4973b96b5a1fd62ce359b0a25043c36c522bfc891"
state = {"busy":False,"message":""}
lock = threading.Lock()
start_lock = threading.Lock()
child = None
closing = threading.Event()
choices = ("qwen2.5:0.5b", "moondream:1.8b")

def download():
    BASE.mkdir(parents=True,exist_ok=True)
    if shutil.disk_usage(BASE).free < 8*1024**3:
        raise ValueError("Free at least 8 GB on the Windows drive and try again.")
    with tempfile.TemporaryDirectory(dir=BASE) as tmp:
        archive = Path(tmp)/"ollama.zip"
        target = Path(tmp)/"engine"
        digest = hashlib.sha256()
        state["message"]="Connecting to GitHub for Ollama…"
        with urllib.request.urlopen(URL,timeout=90) as remote, archive.open("wb") as out:
            while block:=remote.read(1024*1024):
                if closing.is_set(): return
                digest.update(block)
                out.write(block)
                state["message"]=f"Downloading Ollama · {out.tell()//1000000} of 1812 MB"
        if digest.hexdigest()!=DIGEST:
            raise ValueError("Ollama download did not match its expected checksum. Retry setup.")
        state["message"]="Unpacking the verified engine…"
        with zipfile.ZipFile(archive) as z:
            z.extractall(target)
        if not (target/"ollama.exe").is_file():
            raise ValueError("Ollama executable missing from download.")
        target.rename(PORTABLE)

def ensure(check,allow_download=False):
    global child
    with start_lock:
        try:
            check("tags",timeout=2)
            return True
        except ValueError:
            pass
        exe = PORTABLE / "ollama.exe"
        existing = BASE.parent/"Programs"/"Ollama"/"ollama.exe"
        if existing.is_file(): exe=existing
        if not exe.is_file():
            if not allow_download:return False
            download()
        if closing.is_set():return False
        if child is None or child.poll() is not None:
            child = subprocess.Popen([str(exe),"serve"],cwd=str(exe.parent),
                stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                env=dict(os.environ, OLLAMA_HOST="127.0.0.1:11434",OLLAMA_NO_CLOUD="1"),
                creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        for _ in range(30):
            if closing.wait(.5):return False
            try:
                check("tags",timeout=2)
                return True
            except ValueError:pass
        return False

def worker(model,check,opener):
    try:
        if not ensure(check,True):
            raise ValueError("The local engine did not start. Restart Aero and try again.")
        state["message"]="Requesting "+model+"…"
        req=urllib.request.Request("http://127.0.0.1:11434/api/pull",data=json.dumps({"model":model,"stream":True}).encode(),headers={"Content-Type":"application/json"})
        with opener.open(req,timeout=300) as stream:
            for line in stream:
                if closing.is_set():return
                row=json.loads(line)
                if row.get("error"):break
                if row.get("status")=="success":
                    state["message"]=model+" is ready."
                    return
                if row.get("total"):
                    state["message"]=f"{model} · {100*row.get('completed',0)/row['total']:.0f}% of current file"
                else: state["message"]=str(row.get("status","Preparing model…"))[:100]
        raise ValueError("Model download stopped. Check the network and retry.")
    except Exception as exc:
        state["message"]="Setup failed. "+(str(exc) if type(exc) is ValueError else "Check your internet connection and free disk space, then retry.")
    finally:
        state["busy"]=False

def begin(model,check,opener):
    if model not in choices:raise ValueError("Choose chat or vision.")
    with lock:
        if not state["busy"]:
            state.update(busy=True,message="Checking the local engine…")
            threading.Thread(target=worker,args=(model,check,opener),daemon=True).start()
        return state.copy()

def stop():
    closing.set()
    if child and child.poll() is None:child.terminate()
