import sys, os, tempfile, threading
from pathlib import Path

sys.path.insert(0, str(Path("app").resolve()))
import server as s
from playwright.sync_api import sync_playwright

with (
    tempfile.TemporaryDirectory() as d,
    s.ThreadingHTTPServer(("127.0.0.1", 0), s.Handler) as host,
    sync_playwright() as pw,
):

    def local_fixture(endpoint, body=None, timeout=5):
        if endpoint == "tags":
            return {"models": [{"name": "test-vision"}]}
        if endpoint == "show":
            return {"capabilities": ["vision"]}
        if endpoint == "chat":
            assert body["messages"][-1]["images"][0].startswith("/9j/")
            return {"message": {"content": "Fixture sees an image."}}

    s.ollama = local_fixture
    notes = []
    s.note = notes.append
    s.organizer = s.Organizer(Path(d))
    threading.Thread(target=host.serve_forever, daemon=True).start()
    b = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
    p = b.new_page(viewport={"width": 1280, "height": 800}, reduced_motion="reduce")
    p.set_default_timeout(5000)
    issues = []
    p.on("pageerror", lambda e: issues.append(str(e)))
    p.on("console", lambda m: print(m.text[:200]) if m.type == "error" else None)
    p.goto("http://127.0.0.1:" + str(host.server_port))
    p.wait_for_timeout(500)
    p.screenshot(path=str(Path(d) / "capture.png"))
    p.click("#orb")
    p.wait_for_timeout(500)
    assert p.evaluate("player.currentTime") > 0

    def send(t):
        p.fill("#command", t)
        p.click("#run")

    send("Organize demo downloads")
    p.get_by_text("Move 7 files").click()
    p.get_by_text("Moved 7 files.", exact=False).first.wait_for()
    send("Undo demo downloads")
    p.get_by_text("Restore files").click()
    p.get_by_text("Restored 7 files.", exact=False).first.wait_for()
    p.click("#clear")
    p.click("#screen")
    p.get_by_text("Choose a window or screen").wait_for()
    p.click("#close")
    p.click("#upload")
    p.set_input_files("#pick", str(Path(d) / "capture.png"))
    p.locator("#content img").wait_for()
    p.get_by_text("Analyze locally").click()
    p.get_by_text("Open answer in Notepad").click()
    p.get_by_text("Saved the answer", exact=False).first.wait_for()
    assert notes == ["Fixture sees an image."]
    p.click("#settings")
    p.get_by_text("Play welcome").click()
    p.click("#close")
    print(issues)
    assert not issues
    print("browser passed")
    b.close()
    host.shutdown()
