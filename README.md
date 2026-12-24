# Arrow Desktop · Live Voice

A Windows 10 desktop assistant that speaks new answers as they arrive. Ollama streams the words, Piper synthesizes them locally, and the browser plays them in order. No subscription, API key or recorded replies are required.

## Quick start

1. Extract the project into a writable folder. Install [Python 3.12 x64](https://www.python.org/downloads/windows/) with the launcher and PATH option.
2. Run **Install-Voice.bat** once with an internet connection. It creates a virtual environment and installs the voice dependencies and model. Wait for the success message.
3. Install [Ollama](https://ollama.com/download/windows) on Windows 10 22H2 or newer. Start it and choose a model. For example, run the following in PowerShell.

   ```powershell
   ollama pull qwen2.5:0.5b
   ollama pull moondream:1.8b
   ```

4. Run **Start-Arrow.bat**. Click **Settings → Test voice** to hear the current time. In the model selector, choose Qwen for chat and Moondream for images. Other compatible local models also work.
5. Ask a question. Press **Esc** to stop speech, **Read aloud** to replay the answer, or the speaker button to mute automatic playback.

## Desktop features

- Use Ctrl + Space while Arrow has focus for one spoken command. Typed commands work too.
- Launch Chrome, open searches, create a Notepad agenda and organize Downloads with preview and undo.
- Review one screen snapshot or uploaded image before asking the local vision model to explain it.
- Set the voice speed or select a local system voice. Speech starts at a sentence or phrase boundary. Short answers may finish first.

The desktop uses local command rules. Only questions and approved screenshots go to the local Ollama server. The model cannot run commands. The browser sends search terms to the selected public website. Speech can reveal private content to people nearby. Use headphones or mute it before showing sensitive material.

## Project files

[Windows guide](README.txt) · [Recording guide](VIDEO-GUIDE.txt) · [Test report](TESTS.txt)

The source is in app/ and tests/. Run `python -m unittest discover -s tests -v` for core tests. The optional browser check also requires Playwright and Chromium. See TESTS.txt.

The installer retrieves [Piper](https://pypi.org/project/piper-tts/1.3.0/) and [the LJSpeech medium voice](https://huggingface.co/rhasspy/piper-voices/tree/main/en/en_US/ljspeech/medium). Review their respective license terms before redistributing dependencies or weights. The source release excludes installed packages and model weights.

## Publishing your copy

For a new empty GitHub repository, open Git Bash in this extracted folder. Replace YOUR-ACCOUNT and YOUR-REPO before running the last two commands.

```bash
git init -b main
git add .
git status --short
git commit -m "Add Arrow Desktop with streaming local speech"
git remote add origin https://github.com/YOUR-ACCOUNT/YOUR-REPO.git
git push -u origin main
```

For an existing project, clone it first, create a branch and copy the updated source into it. Remove the obsolete app/voice directory from the old release. Review changes with `git status` and `git diff --cached` before committing. Keep .venv, credentials and models out of the commit.
