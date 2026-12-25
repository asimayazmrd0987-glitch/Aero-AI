# Aero AI · Live Voice

A Windows 10 desktop assistant that speaks new answers as they arrive. Ollama streams the words, Piper synthesizes them locally, and the browser plays them in order. No subscription, API key or recorded replies are required.

## Quick start

1. Extract the project into a writable folder. Install [Python 3.12 x64](https://www.python.org/downloads/windows/) with the launcher and PATH option.
2. Run **Setup-Aero.bat** once with an internet connection. It creates a virtual environment and installs the voice dependencies and model. Wait for the success message.
3. Open **Start-Aero.bat**. Select **Settings → Test microphone**. Allow browser access, wait for **Listening**, say “Open YouTube” and pause. The test shows what Aero heard. Reopen Settings to choose a different device if the input meter stays flat.
4. Click the main microphone or press **Ctrl + Space** and repeat the command to open YouTube. Review uncertain results with **Run** or **Try again**. Ask “What is the time?” to check the local Windows clock. These commands work without Ollama.
5. Use **Settings → Test voice** to hear the time. Press **Esc** to interrupt speech or click the speaker to mute automatic playback. For a personalized recording, use **Start-Demo.bat** with the Reid Hollis profile. Start-Aero.bat keeps the general greeting.

## Optional chat and vision

Install [Ollama](https://ollama.com/download/windows) on Windows 10 22H2 or newer. Start it and choose a model. For example, run the following in PowerShell.

   ```powershell
   ollama pull qwen2.5:0.5b
   ollama pull moondream:1.8b
   ```

Select the chat and vision models in Aero. Other compatible installed models also work. Use **Read aloud** to replay a generated answer.

## Desktop features

- Use Ctrl + Space while Aero has focus for one spoken command. Typed commands work too.
- Launch Chrome, open searches, create a Notepad agenda and organize Downloads with preview and undo.
- Review one screen snapshot or uploaded image before asking the local vision model to explain it.
- Set the voice speed or select a local system voice. Speech starts at a sentence or phrase boundary. Short answers may finish first.

The desktop uses local command rules. Only questions and approved screenshots go to the local Ollama server. The model cannot run commands. The browser sends search terms to the selected public website. Speech can reveal private content to people nearby. Use headphones or mute it before showing sensitive material.

## Project files

[Windows guide](README.txt) · [Recording guide](VIDEO-GUIDE.txt) · [Test report](TESTS.txt)

The source is in app/ and tests/. Run `python -m unittest discover -s tests -v` for core tests. The optional browser check also requires Playwright and Chromium. See TESTS.txt.

The full Windows archive includes both speech models. Setup installs packages from the internet. In the source archive, setup also downloads the models. Offline recognition uses [Vosk US English 0.15 small](https://alphacephei.com/vosk/models), copyright 2020 Alpha Cephei Inc, under the [Apache License 2.0](VOSK-LICENSE.txt). Live speech uses [Piper](https://pypi.org/project/piper-tts/1.3.0/) and [the LJSpeech medium voice](https://huggingface.co/rhasspy/piper-voices/tree/main/en/en_US/ljspeech/medium). Review their respective license terms before redistributing dependencies or weights. The source release excludes installed packages and model weights.

## Publishing your copy

Use the source ZIP for GitHub. Copy its contents into your working tree, keep your existing Git history and review the diff before committing. Keep virtual environments, model files, personal notes and credentials out of the repository.
