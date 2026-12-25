"""Windowed entry point for the embedded Windows runtime."""
import os,sys,ctypes,traceback,threading,time
from pathlib import Path
base=Path(__file__).resolve().parent.parent
os.chdir(base)
sys.stdout=sys.stderr=open(os.devnull,"w")
sys.stdin=open(os.devnull,"r")
try:
    import server as s
    import portable,webtools
    webtools.enabled=True
    def monitor(host):
        while not portable.closing.wait(15):
            if time.monotonic()-s.seen>240 and not portable.state["busy"]:
                host.shutdown()
                return
    with s.ThreadingHTTPServer(("127.0.0.1",0),s.Handler) as host:
        url="http://127.0.0.1:"+str(host.server_port)
        threading.Thread(target=portable.ensure,args=(s.ollama,),daemon=True).start()
        threading.Thread(target=monitor,args=(host,),daemon=True).start()
        exe=s.browser_path("edge") or s.browser_path("chrome")
        try:
            if exe:s.subprocess.Popen([exe,"--app="+url,"--window-size=1160,810"])
            else:os.startfile(url)
        except OSError:
            os.startfile(url)
        try:host.serve_forever()
        finally:
            portable.stop()
            webtools.pool.submit(webtools.stop)
            s.live_voice.shutdown()
except Exception:
    ctypes.windll.user32.MessageBoxW(None,"Aero could not start.\n"+traceback.format_exc()[-850:],"Aero AI",16)
