import os, sys, threading, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path("app").resolve()))
import server as s, actions

with (
    tempfile.TemporaryDirectory() as tmp,
    s.ThreadingHTTPServer(("127.0.0.1", 0), s.Handler) as host,
    sync_playwright() as pw,
):
    s.memory.store = Path(tmp) / "test-memory.dat"
    s.memory.history = []
    s.memory.enabled = False
    s.models = lambda: []
    urls = []
    actions.browser = lambda url="", chrome=False: urls.append(url) or "Chrome"
    threading.Thread(target=host.serve_forever, daemon=True).start()
    b = pw.chromium.launch(
        executable_path=os.getenv("CHROMIUM_PATH"),
        args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"],
    )
    p = b.new_page()
    p.set_default_timeout(7000)
    p.goto("http://127.0.0.1:" + str(host.server_port))
    p.click("#sound")
    p.click("#mic")
    p.click("#cancelMic")
    p.locator("#recorder").wait_for(state="hidden")
    p.evaluate("""()=>{micInput.capture=async()=>"AAAA"}""")
    s.recognition.recognize = lambda x: {
        "heard": "open YouTube",
        "confidence": 0.4,
        "review": True,
    }
    p.click("#mic")
    p.get_by_text("I heard", exact=False).first.wait_for()
    assert not urls
    p.click("#approve")
    p.get_by_text("Opened YouTube", exact=False).wait_for()
    assert urls == ["https://www.youtube.com/"]
    p.click("#settings")
    p.get_by_text("Test microphone", exact=True).click()
    p.get_by_text("Microphone test", exact=False).wait_for()
    assert len(urls) == 1
    p.fill("#command", "What is the time?")
    p.click("#run")
    p.locator(".assistant").last.get_by_text("It is ", exact=False).wait_for()
    print(
        "Microphone cancel, low confidence preview and approval, test mode, and typed clock OK"
    )
    b.close()
    host.shutdown()
