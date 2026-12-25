# Aero AI 2.0

**A voice-controlled desktop assistant for Windows x64.** Open a local folder, navigate YouTube, draft a meeting agenda or ask about a screenshot. Aero recognizes English speech and generates spoken replies on your computer. No subscription or paid API key is required.

> **Try it first** · Type “What is the time?” to check the Windows clock. Then say “Open YouTube” followed by “Open the MrBeast channel.” These commands work without a chat model.

[Quick start](#quick-start) · [Examples](#what-can-i-ask) · [Local AI](#optional-chat-and-vision) · [Privacy](#control-and-privacy) · [Build](#build-a-windows-exe) · [Tests](#testing)

## Quick start

### Run a packaged release

If you have the Windows release, launch `Aero-AI-2-Windows.exe` from a trusted download. It expands a private Python runtime and speech models into your Windows user profile on first use. No separate Python installation is needed for the EXE. Use the power button to exit.

### Run this repository

Use 64-bit Windows 10 22H2 or Windows 11 with Microsoft Edge or Google Chrome. Install [Python 3.12 x64](https://www.python.org/downloads/release/python-31210/) with the Windows Python launcher. Choose a short, writable folder such as `C:\Dev\Aero`.

1. Clone the repository or extract the entire source ZIP.
2. Run **Setup.bat** once while online. It creates a virtual environment, installs pinned packages and fetches the speech models. Wait for **Ready**.
3. Run **Start.bat**. Choose **Settings → Test microphone**, allow access, and speak after **Listening** appears. The test displays a transcript without executing the command.
4. Click the main microphone or press **Ctrl + Space** while Aero has focus. Speak one request, then pause. Edit uncertain transcripts before pressing **Run**. Press **Esc** to stop speech or cancel active capture.

For a terminal setup from the repository root, use PowerShell.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --prefer-binary -r requirements.txt
.\.venv\Scripts\python.exe build-tools\models.py
.\.venv\Scripts\python.exe app\launch.py
```

Use `app/launch.py` as the desktop entry point. It starts the local server, enables the managed browser and opens the interface.

## What can I ask?

| Try saying | Expected behavior |
| --- | --- |
| What is the time? | Reads the PC clock in 12-hour format. |
| Open This PC | Requests File Explorer. |
| Open G drive and go to Movies | Checks that the folder exists on a local drive, then asks Explorer to open it. Substitute your drive and folder. |
| Search YouTube for Excel tutorials | Opens a search in a separate browser window. |
| Open the first video | Uses the current YouTube results page. Try “pause”, “resume” or “go back” afterward. |
| Open the MrBeast channel | Navigates to a known handle. For other creators, give an exact @handle or search by name. |
| Open Notepad and write a meeting agenda | Creates a new note from a template. |
| Organize demo downloads | Previews a move of seven sample files. Try “Undo demo downloads” afterward. |
| Explain this error message | Lets you select and review one screenshot before sending it to a local vision model. |

Browser actions operate in Aero’s separate window. Sign-in prompts, consent screens and site layout changes can interrupt navigation. The assistant cannot operate arbitrary applications or execute shell commands supplied by a model. A launch request alone does not establish that a window appeared.

## Optional chat and vision

Open **Desktop mode** or the **Ollama** badge. Choose installed local models or use the download controls. The optional engine download is about 1.8 GB if Ollama is absent. Allow at least 8 GB free on the Windows drive and keep Aero open during setup.

| Model offered | Use |
| --- | --- |
| `qwen2.5:0.5b` | Lightweight chat and proposed desktop actions |
| `moondream:1.8b` | Screenshot analysis |

Aero checks Ollama at `127.0.0.1:11434`. Local commands, microphone input and voice playback work offline after setup. Web visits and downloads require internet access. Small models can misunderstand a request, so review proposed actions carefully.

## Control and privacy

- **Voice** · Whisper and Vosk process microphone clips locally. Piper speaks generated text. Aero keeps no microphone recordings. Turn off automatic matches in Settings to review every recognized command.
- **Actions** · Known commands can run directly. Model proposals and multi-step plans require approval. Review up to five steps before running them. Earlier steps may remain completed if a later step fails.
- **Files** · Start with demo files. Real Downloads moves require a preview and confirmation. Undo applies only to matching, unchanged files with free original names. Back up important files first.
- **Memory** · By default recent conversations stay in the running app. Settings can retain up to eight shortened chat exchanges using Windows account protection. Chat uses up to six recent exchanges as context. New session clears conversation and navigation context. It leaves notes, open pages and file changes in place.
- **Screen and web** · You choose each snapshot. Screenshots are excluded from chat memory. Searches disclose query text to the selected website. External applications can maintain their own histories.

| Local location | Contents |
| --- | --- |
| `%LOCALAPPDATA%\AeroAI` | Packaged runtime, optional portable engine and optional conversation data |
| `%LOCALAPPDATA%\ArrowDesktop` | Notes, demo files and move records retained under the original directory name |
| `models/` and `.venv/` | Source checkout speech weights and Python packages |

## How it works

The app uses a loopback HTTP server with a per-launch token and origin checks. The UI sends typed and recognized commands through the same router. The router handles familiar commands directly and can ask a local model to propose actions from a limited set. The server validates proposals before showing them for approval.

| Area | Source |
| --- | --- |
| Desktop startup and API | [launch.py](app/launch.py), [server.py](app/server.py) |
| Command routing, file operations and browser control | [agent.py](app/agent.py), [actions.py](app/actions.py), [webtools.py](app/webtools.py) |
| Local conversation and optional model setup | [memory.py](app/memory.py), [portable.py](app/portable.py) |
| Voice input and output | [recognition.py](app/recognition.py), [live_voice.py](app/live_voice.py), [microphone.js](app/microphone.js), [speech.js](app/speech.js) |
| Interface | [index.html](app/index.html), [ui.js](app/ui.js), [style.css](app/style.css) |

## Testing

The core tests use the Python standard library and mock desktop side effects.

```powershell
py -3.12 -B -m unittest discover -s tests -v
```

For the additional browser checks, complete setup first. These tests require Playwright Chromium and use simulated devices or services.

```powershell
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe tests\microphone_check.py
.\.venv\Scripts\python.exe tests\browser_check.py
```

Before shipping, test on a clean Windows PC with a physical microphone. Verify an existing and a missing drive, a live YouTube search, demo file moves and undo, model downloads, chat memory across restart and screenshot analysis using [Demo-Error.html](Demo-Error.html). Check that declining an approval runs nothing.

## Build a Windows EXE

Complete setup, install [NSIS 3](https://nsis.sourceforge.io/Download), then run the following from the repository root.

```powershell
.\.venv\Scripts\python.exe build-tools\package_windows.py
```

The script recreates `build/payload`, downloads the embedded Python 3.12.10 x64 runtime, checks its checksum, installs Windows dependencies, verifies imports and compiles [desktop.nsi](build-tools/desktop.nsi). Output goes to `dist/Aero-AI-2-Windows.exe`. Code signing is a separate release step.

**Release checklist** · Change the version and cache directory in the NSIS script for each release. A launcher reuses an existing ready directory. Test fresh installation and relaunch. Publish binaries as release assets. Keep the virtual environment, models, personal data, build output and executables out of Git.

## Troubleshooting

| Symptom | First check |
| --- | --- |
| Microphone meter stays flat | Allow desktop microphone access in Windows and site permission in the browser. Reopen Settings and select the input. |
| No voice or missing speech files | Rerun Setup.bat. If a checksum fails, check the download before changing any expected hash. |
| Browser controls do nothing | Install Edge or Chrome in a standard location and use the window launched by Aero. |
| Chat is unavailable | Open the model selector, check Ollama and refresh. Try a smaller local model if memory is limited. |
| A packaged update looks unchanged | Check the versioned cache directory and build with a new version. |

## Third-party components

See [component notices](ABOUT.txt), [Vosk model license](VOSK-LICENSE.txt), [Whisper license](WHISPER-LICENSE.txt) and the [dependency pins](requirements-windows.lock). Speech weights, third-party runtimes and the compiled release are fetched or generated separately. Review applicable terms before redistributing binaries or weights. No project-wide license has been selected for Aero’s own source.
