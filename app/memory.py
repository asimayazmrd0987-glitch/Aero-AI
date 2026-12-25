import ctypes as c,os,json,threading
from pathlib import Path
store=Path(os.environ.get("LOCALAPPDATA",str(Path.home())))/"AeroAI"/"conversation.dat"
lock=threading.RLock()
class Blob(c.Structure):
    _fields_=[("size",c.c_uint32),("ptr",c.c_void_p)]
def protect(data,decrypt=False):
    buffer=c.create_string_buffer(data)
    src=Blob(len(data),c.addressof(buffer))
    dst=Blob()
    fn=c.windll.crypt32.CryptUnprotectData if decrypt else c.windll.crypt32.CryptProtectData
    if not fn(c.byref(src),None,None,None,None,1,c.byref(dst)):raise ValueError("Windows could not access chat memory.")
    try:return c.string_at(dst.ptr,dst.size)
    finally:c.windll.kernel32.LocalFree(c.c_void_p(dst.ptr))
history=[]
enabled=store.is_file() and os.name=='nt'
if enabled:
    try:history=json.loads(protect(store.read_bytes(),True))[-16:]
    except Exception:enabled=False
def save():
    global enabled
    if enabled:
        store.parent.mkdir(exist_ok=True,parents=True)
        tmp=store.with_suffix('.tmp')
        tmp.write_bytes(protect(json.dumps(history).encode()))
        tmp.replace(store)
def remember(q,answer):
    global enabled
    with lock:
        history.extend([dict(role='user',content=q[:500]),dict(role='assistant',content=answer[:800])])
        del history[:-16]
        try:save()
        except Exception:enabled=False
def configure(mode):
    global enabled
    with lock:
        if mode=='clear':history.clear()
        if mode=='on':enabled=True
        if mode=='off':enabled=False
        if mode in ('clear','off'):store.unlink(missing_ok=True)
        if mode=='on' or mode=='clear' and enabled:
            try:save()
            except Exception:
                enabled=False
                raise ValueError("I couldn't save the conversation under your Windows profile.")
        return dict(enabled=enabled,history=list(history))
