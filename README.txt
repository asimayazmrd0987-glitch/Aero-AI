ARROW DESKTOP  |  WINDOWS 10 LIVE VOICE EDITION
Personal assistant for Reid Hollis  |  English (United States)

START HERE

1. Extract the entire ZIP. Keep Start-Arrow.bat and the app folder together.
2. Install 64-bit Python 3.12 with the Python launcher. Check Add Python to PATH.
   https://www.python.org/downloads/windows/
   Select Python 3.12 x64 for the neural voice environment.
3. Install Chrome for the Chrome demo. Edge can host the app and open searches.
4. Double-click Install-Voice.bat. Wait for the neural voice success message.
   Run Check-Setup.bat to check Python and Windows speech recognition.
5. Double-click Start-Arrow.bat. Keep its console window open in the background.
   If the window does not appear, copy the local URL printed in the console into
   Edge or Chrome. Use the power button to stop the server, or press Ctrl+C in
   the console. Closing just the browser window leaves the server running.
6. Click the glowing Arrow logo to hear the welcome. Use the microphone button
   or Ctrl + Space while Arrow has focus. Wait a moment for recognition to
   initialize, then speak one command. Press Enter to run a typed command.

The app uses Windows components, Python and Piper for neural speech. You do not
need a subscription, API key, Docker, Node.js or administrator privileges.
This is a standalone desktop assistant and does not need the earlier Arrow AI
web project. The application window is a local webpage hosted on your computer.

MICROPHONE

In Windows 10 Settings > Time & Language > Language, install English (United
States) and its Speech component. Under Speech choose English (United States).
In Settings > Privacy > Microphone, allow microphone access for desktop apps.
Check the default recording device under Sound. Check-Setup should list en-US.
Restart after adding a language if the recognizer is missing. Recognition
uses Windows PowerShell 5.1 and System.Speech. No background listening.
Low-confidence recognition goes to the composer for review. Under Settings,
uncheck automatic speech execution to review every recognized command.
If recognition is blocked on a managed PC, use typed commands instead.

LIVE SPEECH

Run Install-Voice.bat once from a writable folder while connected to the
internet. This sets up .venv and downloads the US English LJSpeech medium
voice into models. Arrow verifies the model and configuration before use.
Use Start-Arrow.bat each time afterward. If you move the project, reinstall
the voice in a fresh extracted folder. You do not need a paid voice service.

Click Settings > Test voice. It reads the current time. Change the speed from
0.75x to 1.35x. Select Piper for neural speech or an English Windows voice
available locally in Edge or Chrome. If the neural engine is missing or fails,
Arrow tries a local browser voice. Windows voices may sound less natural.
If Piper fails to load on Windows, install the Microsoft Visual C++ x64
Redistributable and run Install-Voice.bat again. Check your audio output.

Answers appear as the model writes. Speech begins at a sentence break or a
bounded phrase in a long sentence. The last phrase plays even without a period.
Short answers may finish generating before speech begins. The first sentence
can take longer while the voice loads. Performance depends on your CPU and
the selected Ollama model. No audio recordings are needed or saved by Arrow.

Press Esc or Stop speech to silence the current turn while text continues.
Use Read aloud to synthesize the answer again. The speaker button toggles
automatic speech. Starting a new question or listening cancels previous
speech. Preferences are per session. Use headphones for sensitive content.

LOCAL AI AND SCREEN ANALYSIS

Desktop commands work without Ollama. For AI questions or screenshots use
Windows 10 22H2 Home or Pro or newer for the current Ollama Windows installer.
Check with Win + R, winver. Install from https://ollama.com/download/windows
Start Ollama, then run the following in PowerShell, one command at a time.

    ollama pull moondream:1.8b
    ollama pull qwen2.5:0.5b
    ollama list

The first is an example vision model for images. The second is a small text
model for general questions. Either can be installed separately. Downloads
require internet and disk space. You can choose other compatible installed
models. Click Desktop mode or the model badge > Refresh models, then choose
a chat model and a vision model. The settings apply to this session.

Click Screen > Choose a window or screen. Select the target window, not Arrow.
The app takes one still frame and stops sharing. Review the image, edit the
question and click Analyze locally. Alternatively use Screenshot to choose a
PNG, JPEG or WebP under 12 MB. Take a tight crop of small error messages with
Win + Shift + S and save it first. The screenshot is scaled to 1600 pixels on
the long edge. Small models can misread text. Check details before acting.
On an older CPU the first answer can take a while. Close other programs if
memory is tight. A text-only model cannot analyze images.

Ollama is contacted at http://127.0.0.1:11434 only. Keep it local and trusted.
Arrow filters known remote model metadata. For strict offline work disable
cloud functionality in Ollama and disconnect from the internet after setup.
There is no hosted fallback. Each AI question is independent. Model answers
and screen content are never run as commands. Use Open answer in Notepad to
save a response yourself. No continuous screen monitoring or arbitrary control.

EXAMPLE COMMANDS

Hello Arrow
Open Google Chrome
Search YouTube for Excel tutorials
Search Google for Excel shortcuts
Open Calculator
Open Notepad and write a meeting agenda
Write a meeting agenda for the product launch
Open Notepad and write Review the proposal by Friday
Open demo downloads
Organize demo downloads
Undo demo downloads
Open my Downloads folder
Organize my Downloads folder
Undo downloads
Explain what's on my screen
Explain this error message

Known commands use local rules. The meeting agenda is a reusable template.
Notepad opens a newly written UTF-8 file, so existing documents are left alone.
YouTube and Google searches open a results URL in Chrome or Edge. They need
internet and send the search phrase to that site. No automatic account login,
video selection or unrestricted mouse and keyboard control is included.

FILES AND PRIVACY

Organize files has two targets. Demo Downloads contains seven sample files
in %LOCALAPPDATA%\ArrowDesktop\Demo Downloads. Windows Downloads resolves the
actual Windows known folder, which may be redirected. Check the title before
clicking Move. Use demo files during recording. Real folders may contain
sensitive filenames. Back up important files before organizing them.

Up to 200 supported top-level files move per batch. Existing folders, hidden
files, links, system files, installers, unknown types and conflicting names
are skipped. Do not edit the folder while a batch is running. Preview again
if another preview invalidates your earlier selection. Undo restores matching
files when the original name is free. It can leave empty category folders.
Finish batch forgets the local undo record, leaving the files in place.
Use Undo demo downloads to repeat the recording. Do not finish the demo batch
until you are through rehearsing. If necessary, with Arrow closed, rename the
Demo Downloads folder to keep its contents, rename demo-ready and demo-moves.json
if present, then reopen the demo to generate a new sample set.

Notes and local move logs are in %LOCALAPPDATA%\ArrowDesktop. No chat database
is created. New session clears the visible conversation. It leaves notes and
file changes in place. The app does not save screenshot files or microphone
recordings. Browser, OS and Ollama may maintain their own logs. Use a private
Windows profile for filming. The display name does not modify Windows, your
location, your Google account or external sites.

TROUBLESHOOTING

If the app closes at launch, run Start-Arrow.bat from Command Prompt so you
can read the message. Confirm Python 3.12 is installed. Check that the ZIP was
extracted completely. If you cannot hear the greeting, enable audio, click
the logo again, and check the browser volume in Windows Volume Mixer.
If Chrome is missing, install it in its standard location. If Desktop mode
stays visible after installing models, make sure Ollama is running and use
Refresh models. The small example models prioritize low resource use.

See VIDEO-GUIDE.txt for a short filming sequence and TESTS.txt for verification.
