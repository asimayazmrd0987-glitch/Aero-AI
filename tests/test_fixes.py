import base64
import datetime
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import actions
import recognition
import server


class Regression(unittest.TestCase):
    def test_time_phrases(self):
        for phrase in [
            "What is the time",
            "What time is it?",
            "what time is it right now",
            "What’s the time?",
            "what is the current time",
            "Aero, what is the time?",
            "Hey Arrow tell me the time",
            "Can you tell me what time it is please?",
            "current local time",
            "what is the time on my laptop",
            "time",
            "check the time",
        ]:
            with self.subTest(phrase=phrase):
                self.assertEqual(actions.parse(phrase)[0], "time")

    def test_local_12hour_time(self):
        for hour, minute, expected in [
            (8, 38, "8:38 AM"),
            (20, 38, "8:38 PM"),
            (0, 0, "12:00 AM"),
            (12, 0, "12:00 PM"),
            (23, 5, "11:05 PM"),
        ]:
            now = datetime.datetime(2026, 12, 25, hour, minute)
            with (
                patch.object(actions.datetime, "datetime") as dt,
                patch.object(
                    server,
                    "ollama",
                    side_effect=AssertionError("Model queried for clock"),
                ),
            ):
                dt.now.return_value = now
                self.assertEqual(
                    server.dispatch("command", {"text": "What is the time?"}),
                    {"text": "It is " + expected + "."},
                )

    def test_no_misrouting(self):
        for t in [
            "What is the time complexity of merge sort?",
            "Explain how to search YouTube for recipes",
            "How do I open Chrome?",
            "What is a time zone?",
            "What is a YouTube channel?",
        ]:
            self.assertEqual(actions.parse(t)[0], "chat", t)

    def test_foreign_clock(self):
        self.assertEqual(actions.parse("What time is it in Tokyo?")[0], "foreign_clock")

    def test_youtube_variants(self):
        with patch.object(actions, "browser", return_value="Chrome") as browser:
            for t in [
                "Open YouTube",
                "Hey Aero, open YouTube please!",
                "open You Tube",
                "open You-Tube",
                "open youtube.com",
                "launch YouTube",
                "open Chrome and go to YouTube",
                "Open YouTube in Chrome",
                "Aero AI, can you open YouTube?",
            ]:
                result = server.dispatch("command", {"text": t})
                self.assertIn("Opened YouTube", result["text"], t)
                browser.assert_called_with("https://www.youtube.com/")

    def test_youtube_query_download(self):
        self.assertEqual(
            actions.parse("Open YouTube and search for downloads"),
            ("youtube", "downloads"),
        )

    def test_voice_agreement(self):
        for raw, phrase, command in [
            ("open you too", "open you tube", "youtube"),
            ("oh can you too", "open youtube", "youtube"),
            ("wife is the time", "what is the time", "time"),
            ("hey arrow open you too", "hey aero open you tube", "youtube"),
            ("open know cat", "open notepad", "notepad"),
        ]:
            response = recognition.decide(raw, 0.76, phrase, 0.96)
            self.assertFalse(response["review"], raw)
            self.assertEqual(actions.parse(response["heard"])[0], command)

    def test_uncertain(self):
        self.assertTrue(recognition.decide("open youtube", 0.4)["review"])
        self.assertTrue(recognition.decide("open something", 0.97)["review"])
        self.assertTrue(
            recognition.decide("Search YouTube for flowers", 0.99)["review"]
        )

    def test_unrelated(self):
        self.assertEqual(
            recognition.decide("explain this concept", 0.9, "open chrome", 1)["heard"],
            "explain this concept",
        )
        self.assertRaises(ValueError, recognition.decide, "", 0, "open chrome", 1)

    def test_silence(self):
        with self.assertRaisesRegex(ValueError, "audible"):
            server.dispatch(
                "transcribe", dict(pcm=base64.b64encode(bytes(32000)).decode())
            )

    def test_invalid_input(self):
        for data in [None, "?", "AAA="]:
            self.assertRaises(ValueError, recognition.recognize, data)

    def test_date(self):
        self.assertEqual(actions.parse("What's today's date?")[0], "date")

    def test_negated_request(self):
        for spoken in [
            "don't open youtube",
            "never open youtube",
            "do not open youtube",
        ]:
            result = recognition.decide(spoken, 0.9, "open youtube", 1)
            self.assertEqual(actions.parse(result["heard"])[0], "chat")

    def test_demo_profile(self):
        with patch.object(actions, "OWNER", "Reid Hollis"):
            self.assertIn("Reid Hollis", actions.act("Hello", None)["text"])
            self.assertIn("Reid Hollis", actions.act("what is my name", None)["text"])
            self.assertIn("Reid Hollis", actions.agenda())
