import unittest, sys, tempfile, json, threading, urllib.request, urllib.error
from unittest.mock import patch
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import actions as a
import server as s


class Desktop(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)
        self.real = self.path / "Downloads"
        self.real.mkdir()
        self.o = a.Organizer(self.path / "data", self.real)

    def test_commands(self):
        for t, command in [
            ("Open Google Chrome.", "chrome"),
            ("Explain what's on my screen.", "screen"),
            ("Explain this error message.", "screen"),
            ("Open Notepad and write a meeting agenda.", "note"),
            ("Organize my Downloads folder.", "plan"),
            ("Search YouTube for Excel tutorials.", "youtube"),
            ("Open Calculator", "calculator"),
            ("Hello Arrow", "hello"),
            ("Undo demo downloads", "undo"),
            ("Open my Downloads folder", "folder"),
            ("Open Documents", "documents"),
        ]:
            self.assertEqual(a.parse(t)[0], command, t)

    def test_names(self):
        self.assertIn("[Name]", a.agenda())
        self.assertEqual(
            a.act("Hello", self.o)["text"], "Hello! What can I help you with today?"
        )
        self.assertEqual(
            a.act("what is my name", self.o)["text"], "I don't know your name yet."
        )

    def test_youtube(self):
        with patch.object(a, "browser", return_value="Chrome") as launch:
            a.act("Open Chrome and search YouTube for Excel & charts", self.o)
            launch.assert_called_once_with(
                "https://www.youtube.com/results?search_query=Excel+%26+charts"
            )

    def test_note(self):
        with (
            patch.object(a, "DATA", self.path),
            patch.object(a.subprocess, "Popen") as launch,
        ):
            a.act("Open Notepad and write a meeting agenda", self.o)
            exe, dest = launch.call_args[0][0]
            self.assertTrue(exe.endswith("notepad.exe"))
            self.assertIn("Meeting agenda", Path(dest).read_text("utf-8-sig"))

    def test_no_shell(self):
        for t in [
            "run a script",
            "remove all my files",
            "open powershell",
            "delete downloads",
        ]:
            self.assertEqual(a.parse(t)[0], "chat")

    def test_preview_undo(self):
        p = self.o.preview("demo")
        self.assertEqual(len(p["items"]), 7)
        self.assertTrue((self.o.root("demo") / "Tasks.json").exists())
        self.assertIn("Moved 7", self.o.apply(p["plan"])["text"])
        self.assertEqual(list(self.real.iterdir()), [])
        self.assertRaises(ValueError, self.o.apply, p["plan"])
        o = a.Organizer(self.path / "data", self.real)
        self.assertIn("Restored 7", o.apply(o.preview("demo", True)["plan"])["text"])

    def test_no_clobber(self):
        file = self.real / "notes.txt"
        file.write_text("first")
        p = self.o.preview("downloads")
        folder = self.real / "Documents"
        folder.mkdir()
        (folder / file.name).write_text("second")
        self.assertIn("Moved 0", self.o.apply(p["plan"])["text"])
        self.assertEqual(file.read_text(), "first")
        self.assertEqual((folder / file.name).read_text(), "second")

    def test_modified(self):
        file = self.real / "notes.txt"
        file.write_text("first")
        p = self.o.preview("downloads")
        file.write_text("different text")
        self.assertIn("Moved 0", self.o.apply(p["plan"])["text"])

    def test_changed_after(self):
        self.o.apply(self.o.preview("demo")["plan"])
        (self.o.root("demo") / "Code" / "Tasks.json").write_text("changed later")
        self.assertIn(
            "Restored 6", self.o.apply(self.o.preview("demo", True)["plan"])["text"]
        )

    def test_links(self):
        target = self.path / "target"
        target.mkdir()
        try:
            (self.real / "Documents").symlink_to(target, target_is_directory=True)
        except OSError:
            self.skipTest("Symlink unavailable")
        (self.real / "test.txt").write_text("example")
        self.assertNotIn("plan", self.o.preview("downloads"))

    def test_cloud_filter(self):
        with patch.object(
            s,
            "ollama",
            return_value={
                "models": [
                    {"name": "test:cloud"},
                    {"name": "real"},
                    {"name": "vpn", "remote_host": "example"},
                ]
            },
        ):
            self.assertEqual(s.models(), ["real"])

    def test_image_request(self):
        with patch.object(
            s,
            "ollama",
            side_effect=[
                {"models": [{"name": "vision"}]},
                {"capabilities": ["vision"]},
            ],
        ):
            payload = s.build_chat(dict(model="vision", question="what?", image="/9j/"))
            self.assertTrue(payload["stream"])
            self.assertEqual(payload["messages"][-1]["images"], ["/9j/"])

    def test_no_recordings(self):
        self.assertFalse(list(s.ROOT.rglob("*.wav")))
        self.assertFalse(list(s.ROOT.rglob("*.mp3")))

    def test_token_reader(self):
        from io import BytesIO

        rows = [
            {"message": {"content": "Hello "}},
            {"message": {"content": "Reid."}, "done": True},
        ]
        with patch.object(
            s.opener,
            "open",
            return_value=BytesIO(b"\n".join(json.dumps(row).encode() for row in rows)),
        ):
            self.assertEqual(list(s.ollama_tokens({})), ["Hello ", "Reid."])

    def test_interrupted_stream(self):
        from io import BytesIO

        with patch.object(
            s.opener, "open", return_value=BytesIO(b'{"message":{"content":"partial"}}')
        ):
            self.assertRaises(ValueError, list, s.ollama_tokens({}))

    def test_bad_speed(self):
        self.assertRaises(ValueError, s.live_voice.synthesize, "test", 5)

    def test_remote_model_rejected(self):
        with patch.object(
            s,
            "ollama",
            side_effect=[
                {"models": [{"name": "alias"}]},
                {"remote_host": "example.invalid"},
            ],
        ):
            self.assertRaises(
                ValueError, s.build_chat, dict(model="alias", question="what?")
            )

    def test_server(self):
        with s.ThreadingHTTPServer(("127.0.0.1", 0), s.Handler) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                url = "http://127.0.0.1:" + str(server.server_port)
                for headers in [
                    {},
                    {"X-Arrow": s.TOKEN, "Origin": "https://example.org"},
                    {"Origin": url, "X-Arrow": "bad"},
                ]:
                    with self.assertRaises(urllib.error.HTTPError) as err:
                        s.opener.open(
                            urllib.request.Request(url + "/command", b"{}", headers)
                        )
                    self.assertEqual(err.exception.code, 403)
                self.assertIn(
                    b"Hello!",
                    s.opener.open(
                        urllib.request.Request(
                            url + "/command",
                            b'{"text":"Hello"}',
                            {"Origin": url, "X-Arrow": s.TOKEN},
                        )
                    ).read(),
                )
            finally:
                server.shutdown()


if __name__ == "__main__":
    unittest.main()
