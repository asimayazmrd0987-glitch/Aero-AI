AERO AI  |  WINDOWS 10 x64

START HERE

1. Stop any old copy with its power button. Extract the whole ZIP into a new,
   writable folder. Keep the files together. Do not reuse an old virtual
   environment. Use Edge or Chrome for the app window.
2. Install Python 3.12 x64 with the Python launcher and Add Python to PATH.
   https://www.python.org/downloads/release/python-31210/
3. Double-click Setup-Aero.bat once while online. It creates .aero-env,
   installs the Python packages and checks both speech engines. The full ZIP
   includes the speech models. The smaller source ZIP downloads them during
   setup. Wait for the Ready message. No paid service or API key is needed.
4. Double-click Start-Aero.bat and keep its console open. For a recording
   using the display name Reid Hollis, use Start-Demo.bat instead. The demo
   uses the same desktop permissions and file locations as normal mode.
5. Choose Settings > Test microphone. Allow access when asked. Wait for
   Listening, say "Open YouTube" and pause. Check the text. This test only
   shows the transcript. To run the command, click the main microphone and
   repeat it, or type it and press Enter.
6. Ask "What is the time?" Compare the answer with the Windows taskbar. Aero
   reads the computer's local clock in AM/PM. No model, network or location
   is needed for the clock. If the taskbar is wrong too, check Windows
   Settings > Time & Language > Date & time, including your time zone.
7. Use the power button to stop Aero or press Ctrl+C in its console. Closing
   just the browser window leaves the local server running. If the app window
   does not appear, open the local address printed in the console in Edge
   or Chrome. The address can change, so the browser may ask for access again.

MICROPHONE

Click the mic or press Ctrl + Space while Aero has focus. One click listens
for one English command. The offline Vosk engine shows the active input and
volume meter. After speaking, pause briefly or click Done. Click Cancel or
press Esc during capture to discard. Each clip is limited to 18 seconds.
The browser sends microphone samples only to the local Aero process for
recognition in memory. The app saves no recordings.

Clear commands usually run automatically. Uncertain results and dictated
web searches appear for review. Edit the words and press Run or Enter, or
click Try again. In Settings, clear "Run confident speech matches
automatically" to review every command. Empty the text box before speaking
a new command. Aero preserves an existing draft.

If the level stays flat or no words appear, check in this order.

- Open Windows Settings > Privacy > Microphone. Allow microphone access for
  this device and desktop apps. Check the physical mute switch on the headset.
- In Windows Settings > System > Sound > Input, select your microphone and
  verify that its test bar moves. Check input volume under Device properties.
- Allow the microphone in the browser for Aero's local address. If blocked,
  open the same address in a regular tab, change site permissions and reload.
- After granting permission, reopen Aero Settings and select the correct
  microphone under Offline English. Use Test microphone again. Reduce
  background noise and try speaking closer. A headset can reduce feedback.
- If Offline English is missing, run Check-Setup.bat and Setup-Aero.bat, then
  restart the app. For DLL errors install Microsoft's Visual C++ x64 runtime.
  If a model is damaged, extract a fresh ZIP and repeat setup.
- Windows Speech is an optional fallback using the Windows default input
  and English speech pack. This mode has no live level meter. To add the
  pack, go to Settings > Time & Language > Language > English (United States)
  > Options > Speech. Typed commands work without a microphone.

LIVE SPEECH

Settings > Test voice reads the current time. Select the Piper neural voice
or a local system voice and adjust the speed. Speech starts when a sentence
or phrase is ready. The first sentence can take longer as the model loads.
Aero tries a local browser voice if Piper is unavailable. No prerecorded
replies are included. Voice and microphone settings apply to this session.

Press Esc or Stop speech to silence playback while text continues. Use Read
aloud to hear an AI answer again. The speaker button toggles automatic speech.
Starting another question or listening stops the previous reply. Use headphones
for sensitive content.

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

Click Screen > Choose a window or screen. Select the target window, not Aero.
The app takes one still frame and stops sharing. Review the image, edit the
question and click Analyze locally. Alternatively use Screenshot to choose a
PNG, JPEG or WebP under 12 MB. Take a tight crop of small error messages with
Win + Shift + S and save it first. The screenshot is scaled to 1600 pixels on
the long edge. Small models can misread text. Check details before acting.
On an older CPU the first answer can take a while. Close other programs if
memory is tight. A text-only model cannot analyze images.

Ollama is contacted at http://127.0.0.1:11434 only. Keep it local and trusted.
Aero filters known remote model metadata. For strict offline work disable
cloud functionality in Ollama and disconnect from the internet after setup.
There is no hosted fallback. Each AI question is independent. Model answers
and screen content are never run as commands. Use Open answer in Notepad to
save a response yourself. No continuous screen monitoring or arbitrary control.

EXAMPLE COMMANDS

Hello Aero
What is the time?
Open YouTube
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
until you are through rehearsing. If necessary, with Aero closed, rename the
Demo Downloads folder to keep its contents, rename demo-ready and demo-moves.json
if present, then reopen the demo to generate a new sample set.

Notes and local move logs are in %LOCALAPPDATA%\ArrowDesktop. No chat database
is created. New session clears the visible conversation. It leaves notes and
file changes in place. The app does not save screenshot files or microphone
recordings. Browser, OS and Ollama may maintain their own logs. Use a private
Windows profile for filming. The display name does not modify Windows, your
location, your Google account or external sites.

TROUBLESHOOTING

If the app closes at launch, run Start-Aero.bat from Command Prompt so you
can read the message. Confirm Python 3.12 is installed. Check that the ZIP was
extracted completely. If you cannot hear the greeting, enable audio, click
the logo again, and check the browser volume in Windows Volume Mixer.
If Chrome is missing, install it in its standard location. If Desktop mode
stays visible after installing models, make sure Ollama is running and use
Refresh models. The small example models prioritize low resource use.

See VIDEO-GUIDE.txt for a short filming sequence and TESTS.txt for verification.
