import sys, os, tempfile, threading, time
from pathlib import Path

sys.path.insert(0, str(Path("app").resolve()))
import server as s
from playwright.sync_api import sync_playwright

with (
    tempfile.TemporaryDirectory() as d,
    s.ThreadingHTTPServer(("127.0.0.1", 0), s.Handler) as host,
    sync_playwright() as pw,
):
    s.memory.store = Path(d) / "test-memory.dat"
    s.memory.history = []
    s.memory.enabled = False

    def local_fixture(endpoint, body=None, timeout=5):
        if endpoint == "tags":
            return {"models": [{"name": "test-vision"}]}
        if endpoint == "show":
            return {"capabilities": ["vision"]}

    if os.getenv("ARROW_TEST_MODELS"):
        s.live_voice.BASE = Path(os.environ["ARROW_TEST_MODELS"])
    assert s.live_voice.installed(), "Install the voice first."
    s.live_voice.engine()
    calls = []
    real_synth = s.live_voice.synthesize

    def checked_speech(text, speed):
        calls.append(text)
        data = real_synth(text, speed)
        assert data[:4] == b"RIFF" and len(data) > 1000
        return data

    s.live_voice.synthesize = checked_speech
    release = threading.Event()

    def simulated_stream(payload):
        assert payload["stream"]
        if "images" in payload["messages"][-1]:
            yield "Fixture sees an image."
        else:
            yield "The total is 3."
            yield "14 dollars. "
            release.wait(timeout=20)
            yield "This is the final"
            yield " answer"

    s.ollama_tokens = simulated_stream
    s.ollama = local_fixture
    notes = []
    s.note = notes.append
    s.organizer = s.Organizer(Path(d))
    threading.Thread(target=host.serve_forever, daemon=True).start()
    b = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
    p = b.new_page(viewport={"width": 1280, "height": 800}, reduced_motion="reduce")
    p.set_default_timeout(15000)
    issues = []
    p.on("pageerror", lambda e: issues.append(str(e)))
    p.on("console", lambda m: print(m.text[:200]) if m.type == "error" else None)

    def wait_for(expr):
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            if p.evaluate(expr):
                return
            p.wait_for_timeout(50)
        raise AssertionError((expr, issues, calls, p.locator("body").inner_text()))

    p.goto("http://127.0.0.1:" + str(host.server_port))
    p.wait_for_timeout(500)
    p.screenshot(path=str(Path(d) / "capture.png"))
    p.click("#orb")
    p.wait_for_timeout(500)
    wait_for("speech.source !== null")
    p.keyboard.press("Escape")
    assert p.evaluate("!speech.active")
    assert "Hello!" in calls[0]

    def send(t):
        p.fill("#command", t)
        p.click("#run")

    send("What is the total?")
    wait_for("speech.source !== null")
    assert calls[-1] == "The total is 3.14 dollars.", calls
    assert p.locator("#run").is_disabled()
    release.set()
    wait_for("!speech.active")
    assert calls[-1] == "This is the final answer", calls
    p.get_by_text("Read aloud", exact=True).click()
    wait_for("speech.source !== null")
    wait_for("!speech.active")
    assert calls[-2:] == ["The total is 3.14 dollars.", "This is the final answer"], (
        calls
    )
    p.click("#sound")
    n = len(calls)
    send("What is the total?")
    wait_for("!document.getElementById('run').disabled")
    assert len(calls) == n
    p.click("#sound")
    p.click("#clear")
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
    p.get_by_text("Open answer in Notepad").wait_for()
    wait_for("speech.source !== null")
    assert calls[-1] == "Fixture sees an image."
    p.get_by_text("Open answer in Notepad").click()
    p.get_by_text("Saved the answer", exact=False).first.wait_for()
    assert notes == ["Fixture sees an image."]
    p.click("#settings")
    p.get_by_text("Play welcome").click()
    p.click("#close")
    wait_for("speech.source !== null")
    print(issues)
    assert not issues

    b.close()
    host.shutdown()
    s.live_voice.shutdown()
    print("Browser checks passed")
