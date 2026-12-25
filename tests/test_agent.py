"""Regression tests for the Windows agent. Network and desktop effects are mocked."""
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import agent
import actions
import server
import webtools
import memory


class Agent(unittest.TestCase):
    def setUp(self):
        self.urls = []
        for mock in (patch.object(webtools, 'enabled', True),
                     patch.object(webtools, 'run', lambda url: self.urls.append(url) or 'Verified'),
                     patch.object(agent, 'pending', {}), patch.object(agent, 'site', ''),
                     patch.object(agent, 'directory', None), patch.object(agent, 'last_channel', ''),
                     patch.object(memory, 'history', []), patch.object(memory, 'enabled', False)):
            mock.start()
            self.addCleanup(mock.stop)

    def send(self, text):
        return server.dispatch('command', {'text': text})

    def test_transcripts(self):
        self.send("i want you to open a YouTube for me")
        self.send("he is open YouTube and go to the chain old mr beast")
        self.assertEqual(self.urls, ["https://www.youtube.com/", "https://www.youtube.com/@MrBeast"])

    def test_channel(self):
        for cmd in ["Now go to MrBeast's channel", "open the Mr Beast channel",
                    "go to his channel", "open @MrBeast"]:
            self.send(cmd)
            self.assertEqual(self.urls[-1], "https://www.youtube.com/@MrBeast")

    def test_unknown(self):
        self.send("open the Great Recipes channel")
        self.assertIn("search_query=Great+Recipes", self.urls[-1])

    def test_paths(self):
        for cmd in ["Open my PC and then go to G drive and open the Movies folder",
                    "Open G drive and go to Movies", "Go to partition G and then open Movies",
                    "Open This PC, go to my G drive, and open the Movies folder",
                    r"Open G:\Movies", "Open drive G then open Movies"]:
            with patch.object(agent, 'folder', return_value="ok") as fn:
                self.send(cmd)
                fn.assert_called_once_with("G:\\movies")

    def test_subfolder(self):
        self.assertEqual(agent.parse("Open drive G then open Projects and then open Aero"),
                         ("folder", "G:\\projects\\aero"))

    def test_pc(self):
        with patch.object(agent.subprocess, "Popen") as launch:
            self.send("Open This PC")
            self.assertEqual(launch.call_args.args[0][-1], "shell:MyComputerFolder")

    def test_unsafe(self):
        for path in [r"\\other\test", r"G:\..\hidden", r"C:\con", r"C:\x:stream",
                     "C:relative", "https://x", r"D:\folder?"]:
            self.assertRaises(ValueError, agent.checked_path, path)

    def test_approval(self):
        r = self.send("Open YouTube and then open Calculator")
        self.assertEqual(self.urls, [])
        with patch.object(actions.subprocess, "Popen") as app:
            server.dispatch("approve-actions", dict(token=r["approval"]))
            app.assert_called_once()
            self.assertRaises(ValueError, agent.approve, r["approval"], None)
        self.assertEqual(self.urls, ["https://www.youtube.com/"])

    def test_model(self):
        def api(*args):
            plan = {"steps": [{"tool": "youtube", "argument": "excel"}]}
            return {"message": {"content": json.dumps(plan)}}
        r = agent.command("Bring me a tutorial", None, "example", api, [])
        self.assertIn("approval", r)
        self.assertFalse(self.urls)
        agent.approve(r["approval"], None)
        self.assertIn("search_query=excel", self.urls[0])

    def test_unsafe_model(self):
        def api(*args):
            return {"message": {"content": '{"steps":[{"tool":"shell","argument":"example"}]}'}}
        self.assertEqual(agent.propose("open something", "example", api, []), [])

    def test_memory(self):
        memory.remember("I am learning C++", "How is it going?")
        with patch.object(server, "ollama", side_effect=[{"models": [{"name": "local"}]}, {}]):
            msgs = server.build_chat(dict(model="local", question="what am I learning?"))["messages"]
        self.assertIn("C++", msgs[-3]["content"])
        with patch.object(memory, 'store'):
            self.assertEqual(server.dispatch("memory", {"mode": "clear"})["history"], [])

    def test_no_negation(self):
        self.send("don't open youtube")
        self.assertFalse(self.urls)

    def test_follow_search(self):
        self.send("Open YouTube")
        self.send("Now search for Excel")
        self.assertIn("search_query=Excel", self.urls[-1])
