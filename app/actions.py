"""Windows integrations and a narrowly scoped, reversible file organizer."""

import datetime
import json
import os
import re
import secrets
import stat
import subprocess
import threading
import uuid
from pathlib import Path
from urllib.parse import urlencode

OWNER = "Reid Hollis" if os.environ.get("AERO_DEMO_PROFILE") == "1" else "[Name]"
DATA = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "ArrowDesktop"
SYSTEM = Path(os.environ.get("SystemRoot", "C:/Windows")) / "System32"
GROUPS = {
    "Documents": "pdf doc docx odt txt rtf md ppt pptx",
    "Spreadsheets": "xls xlsx ods csv tsv",
    "Pictures": "jpg jpeg png gif webp heic bmp svg",
    "Audio": "mp3 wav m4a flac ogg",
    "Videos": "mp4 mov avi mkv webm",
    "Archives": "zip 7z tar gz rar",
    "Code": "js css html py cpp java json ts rs",
}
EXT = {"." + s: g for g, exts in GROUPS.items() for s in exts.split()}
DEMO = {
    "Project brief.txt": "Project brief\nRecord a hands-free desktop demonstration.",
    "Weekly budget.csv": "Category,USD\nTravel,80\nEquipment,120\n",
    "Team notes.md": "# Team notes\n- Review the demo\n- Check the audio",
    "Schedule.csv": "Time,Task\n10:00 AM,Team review",
    "Welcome.html": "<!doctype html><title>Welcome</title><h1>Welcome to Aero</h1>",
    "Tasks.json": '["Storyboard","Record","Review"]',
    "Ideas.txt": "Try the screen explanation next.",
}


def downloads():
    if os.name != "nt":
        return Path.home() / "Downloads"
    import ctypes
    from ctypes import wintypes as w

    shell = ctypes.WinDLL("shell32")
    function = shell.SHGetKnownFolderPath
    function.argtypes = [
        ctypes.c_void_p,
        w.DWORD,
        w.HANDLE,
        ctypes.POINTER(ctypes.c_void_p),
    ]
    function.restype = ctypes.c_long
    guid = ctypes.create_string_buffer(
        uuid.UUID("374DE290-123F-4565-9164-39C4925E467B").bytes_le
    )
    ptr = ctypes.c_void_p()
    if function(guid, 0, None, ctypes.byref(ptr)) != 0:
        raise ValueError("Windows could not locate Downloads.")
    try:
        return Path(ctypes.wstring_at(ptr))
    finally:
        ctypes.windll.ole32.CoTaskMemFree(ptr)


def linked(p):
    return p.is_symlink() or bool(
        getattr(p.lstat(), "st_file_attributes", 0)
        & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 1024)
    )


def folder(p):
    if not p.is_dir() or linked(p):
        raise ValueError("Choose a regular folder. Links and junctions are excluded.")


def stamp(p):
    s = p.lstat()
    if not stat.S_ISREG(s.st_mode) or linked(p):
        raise ValueError("Not a regular file.")
    return [s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns]


def free(p):
    return not os.path.lexists(p)


def local_name(n):
    return (
        isinstance(n, str)
        and n not in ("", ".", "..")
        and not any(x in n for x in "/\\:")
    )


def safe_move(src, dst):
    if not free(dst):
        raise FileExistsError()
    if os.name == "nt":
        src.rename(dst)  # Windows rename rejects existing destinations.
    else:  # Used by the tests on POSIX.
        os.link(src, dst, follow_symlinks=False)
        src.unlink()


class Organizer:
    def __init__(self, data=DATA, real=None):
        self.data = data
        self.real = real
        self.lock = threading.Lock()
        self.plans = {}

    def root(self, scope):
        if scope == "downloads":
            return self.real or downloads()
        if scope != "demo":
            raise ValueError("Unknown folder.")
        p = self.data / "Demo Downloads"
        p.mkdir(parents=True, exist_ok=True)
        folder(p)
        marker = self.data / "demo-ready"
        if not marker.exists():
            for name, content in DEMO.items():
                if free(p / name):
                    with (p / name).open("x", encoding="utf-8") as f:
                        f.write(content)
            marker.touch()
        return p

    def log(self, scope):
        return self.data / (scope + "-moves.json")

    def save(self, scope, items):
        self.data.mkdir(exist_ok=True, parents=True)
        p = self.log(scope)
        tmp = p.with_suffix("." + secrets.token_hex(8) + ".tmp")
        with tmp.open("x", encoding="utf-8") as f:
            json.dump(items, f)
        tmp.replace(p)

    def preview(self, scope, undo=False):
        with self.lock:
            root = self.root(scope)
            folder(root)
            log = self.log(scope)
            old = json.loads(log.read_text("utf-8")) if log.exists() else []
            if not undo and old:
                raise ValueError(
                    "An earlier move is still reversible. Undo it first or finish that batch in Files."
                )
            items = []
            if undo:
                items = old
            else:
                for p in sorted(root.iterdir(), key=lambda f: f.name.casefold()):
                    group = EXT.get(p.suffix.lower())
                    if not group or p.name.startswith((".", "~")):
                        continue
                    try:
                        meta = stamp(p)
                        if getattr(p.stat(), "st_file_attributes", 0) & 6:
                            continue
                        if not free(root / group):
                            folder(root / group)
                        if not free(root / group / p.name):
                            continue
                    except (OSError, ValueError):
                        continue
                    items.append([p.name, group, meta])
                    if len(items) >= 200:
                        break
            if not items:
                return dict(
                    text="No previous moves to undo."
                    if undo
                    else "No eligible files. Existing names, folders and unknown types are left alone."
                )
            token = secrets.token_urlsafe(18)
            self.plans = {token: (scope, undo, items, root)}
            return dict(
                plan=token,
                undo=undo,
                scope=scope,
                items=[dict(name=n, group=g) for n, g, _ in items],
                text=f"Review {len(items)} file moves. Nothing has changed yet.",
            )

    def apply(self, token):
        with self.lock:
            if token not in self.plans:
                raise ValueError("Preview expired. Please review the files again.")
            scope, undo, items, root = self.plans.pop(token)
            if root != self.root(scope):
                raise ValueError("Folder changed. Preview again.")
            folder(root)
            remaining = list(items) if undo else []
            count = 0
            for item in items:
                name, group, meta = item
                if not local_name(name) or group not in GROUPS:
                    continue
                src, dst = root / name, root / group / name
                if undo:
                    src, dst = dst, src
                try:
                    if not undo:
                        (root / group).mkdir(exist_ok=True)
                    folder(root / group)
                    if not free(dst) or stamp(src) != meta:
                        continue
                    if not undo:
                        self.save(scope, remaining + [item])
                    safe_move(src, dst)
                except (ValueError, OSError):
                    continue
                if undo:
                    remaining.remove(item)
                else:
                    remaining.append(item)
                count += 1
                self.save(scope, remaining)
            self.save(scope, remaining)
            return dict(
                text=f"{'Restored' if undo else 'Moved'} {count} files. Skipped {len(items) - count}.",
                scope=scope,
                done=True,
            )

    def finish(self, scope):
        with self.lock:
            self.root(scope)
            self.plans.clear()
            self.save(scope, [])
            return dict(text="Move history cleared. Your files are still in place.")


def browser_path(kind):
    relative = {
        "chrome": "Google/Chrome/Application/chrome.exe",
        "edge": "Microsoft/Edge/Application/msedge.exe",
    }[kind]
    for var in ["ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"]:
        if os.environ.get(var):
            candidate = Path(os.environ[var]) / relative
            if candidate.is_file():
                return str(candidate)
    return None


def browser(url="", chrome=False):
    exe = browser_path("chrome")
    if not exe and not chrome:
        exe = browser_path("edge")
    if not exe and url and not chrome and os.name == "nt":
        os.startfile(url)
        return "your default browser"
    if not exe:
        raise ValueError(
            "Install Google Chrome first." if chrome else "Install Chrome or Edge."
        )
    subprocess.Popen([exe] + ([url] if url else []))
    return "Chrome" if "chrome.exe" in exe.lower() else "Edge"


def agenda(topic="Team meeting"):
    today = datetime.date.today()
    month = "January February March April May June July August September October November December".split()[
        today.month - 1
    ]
    date = f"{month} {today.day}, {today.year}"
    return f"""{topic} | Meeting agenda
{date}
Facilitator: {OWNER}
Duration: 30 minutes

  5 min   Welcome and goals
 10 min   Progress updates
 10 min   Decisions and blockers
  5 min   Assign owners and deadlines

Action items
- Task / Owner / Due date
- Task / Owner / Due date
"""


def note(content):
    folderpath = DATA / "Notes"
    folderpath.mkdir(parents=True, exist_ok=True)
    dest = folderpath / (
        "Note "
        + datetime.datetime.now().strftime("%Y-%m-%d %H-%M-%S")
        + " "
        + secrets.token_hex(2)
        + ".txt"
    )
    with dest.open("x", encoding="utf-8-sig") as f:
        f.write(content)
    subprocess.Popen([str(SYSTEM / "notepad.exe"), str(dest)])


def clock_text(now=None):
    """Use the Windows local wall clock. Never ask the language model for time."""
    now = now if now is not None else datetime.datetime.now()
    return f"It is {now.hour % 12 or 12}:{now.minute:02d} {'PM' if now.hour >= 12 else 'AM'}."


def parse(text):
    t = re.sub(r"\s+", " ", text.replace("’", "'").strip()).rstrip(".!? ,")
    t = re.sub(
        r"^(?:(?:(?:hey|ok|okay)[, ]+)?(?:arrow|aero|air[ -]?o)(?: ai)?[, :]+|please[, ]+|(?:can|could|would|will) you[, ]+)+",
        "",
        t,
        flags=re.I,
    )
    t = re.sub(r"[, ]+please$", "", t, flags=re.I).rstrip(".,!? ")
    low = t.casefold()
    clock = re.sub(r"\bwhat(?:'s|s)\b", "what is", low)
    clock = re.sub(r"^(?:(?:tell|give|show) me |(?:do you )?know |check )", "", clock)
    if re.fullmatch(
        r"(?:what(?: is)? )?(?:(?:the|my|your) )?(?:(?:current|local|system|windows|actual) ){0,2}"
        r"time(?: (?:is it|it is|is))?(?: (?:here|on my (?:pc|computer|laptop)))?(?: (?:now|right now|currently))?",
        clock,
    ) or clock in {
        "what does the clock say",
        "what hour is it",
        "what time do you have",
        "time check",
    }:
        return "time", ""
    if re.fullmatch(
        r"(?:what is )?(?:the )?(?:current |today's )?date(?: today)?|what day is it(?: today)?",
        clock,
    ):
        return "date", ""
    if re.fullmatch(
        r"(?:what(?: is)? )?(?:the )?(?:current )?time(?: is it)? (?:in|at|for) .+",
        clock,
    ):
        return "foreign_clock", ""
    low = re.sub(r"\byou[- ]*tube(?:\.com)?\b", "youtube", low)
    if re.match(
        r"^(explain|analy[sz]e|describe|read|what|help|look|check|take|show|tell)", low
    ) and re.search(
        r"\b(screen|screenshot|display|error message|on my monitor)\b", low
    ):
        return "screen", text
    if re.fullmatch(
        r"(?:undo|restore|reverse|organize|organise|sort|tidy|clean up|arrange|open|show) (?:my |the )?(?:(?:sample|demo) )?(?:downloads?(?: folder)?|demo folder)(?: by (?:type|file type))?",
        low,
    ):
        scope = "demo" if "demo" in low or "sample" in low else "downloads"
        if re.match(r"^(undo|restore|reverse)", low):
            return "undo", scope
        if re.match(r"^(organize|organise|sort|tidy|clean up|arrange)", low):
            return "plan", scope
        if re.match(r"^(open|show)", low):
            return "folder", scope
    if re.fullmatch(r"(?:open|show) (?:my )?documents(?: folder)?", low):
        return "documents", ""
    m = re.search(
        r"^(?:(?:open (?:google )?chrome and (?:then )?)?(?:open|search|launch|find|go to|browse) )?you[- ]*tube[, ]+(?:and (?:then )?search (?:for )?|for |search for |search |and find |about )(.+)",
        t,
        re.IGNORECASE,
    )
    if not m:
        m = re.match(
            r"^(?:search(?: for)?|find|look up|play) (.+?) on you\s*tube$",
            t,
            re.IGNORECASE,
        )
    if m:
        return "youtube", m[1]
    if re.fullmatch(
        r"(?:(?:open|launch|start|go to|take me to|visit|bring up) (?:the )?)?(?:(?:google )?chrome and (?:then )?(?:open |go to )?)?youtube(?: app| website| in (?:google )?chrome)?",
        low,
    ):
        return "youtube", ""
    m = re.match(
        r"^(?:google|search (?:google|the web)(?: for)?|look up) (.+)", t, re.IGNORECASE
    )
    if m:
        return "google", m[1]
    if "agenda" in low and re.match(
        r"^(create|open|make|draft|write|prepare|launch|start)", low
    ):
        topic = re.search(r"agenda for (.+?)(?: in notepad)?$", t, re.IGNORECASE)
        return "note", agenda(topic[1] if topic else "Team meeting")
    m = re.match(
        r"^(?:open |launch |start )?note\s*pad[, ]+(?:and )?(?:write|type|say)[: ]+(.+)",
        t,
        re.IGNORECASE,
    )
    if m:
        return "note", m[1]
    m = re.match(r"^(?:write|type) (.+) in note\s*pad$", t, re.IGNORECASE)
    if m:
        return "note", m[1]
    if re.fullmatch(
        r"(?:open|start|launch)(?: up)? (?:google )?chrome(?: browser)?", low
    ):
        return "chrome", ""
    if re.fullmatch(r"(?:open|start|launch) note\s*pad", low):
        return "notepad", ""
    if re.fullmatch(r"(?:open|start|launch) (?:the )?calculator", low):
        return "calculator", ""
    if low in ("who am i", "what is my name", "what is my name again"):
        return "unknown_name", ""
    if low in ("hello aero", "hello aero ai", "hello arrow", "hello", "hi", "hey"):
        return "hello", ""
    return "chat", text


def act(text, organizer):
    cmd, arg = parse(text)
    if cmd in ("plan", "undo"):
        return organizer.preview(arg, cmd == "undo")
    if cmd in ("screen", "chat"):
        return {"request": cmd, "question": arg}
    if cmd == "unknown_name":
        return {
            "text": f"Your name is {OWNER}."
            if OWNER != "[Name]"
            else "I don't know your name yet."
        }
    if cmd == "hello":
        greeting = "Hello!" if OWNER == "[Name]" else f"Hello, {OWNER}!"
        return {"text": greeting + " What can I help you with today?"}
    if cmd == "time":
        return {"text": clock_text()}
    if cmd == "date":
        return {"text": datetime.datetime.now().strftime("Today is %A, %B %d, %Y.")}
    if cmd == "foreign_clock":
        return {"text": "I can check this computer's local time only. " + clock_text()}
    if cmd == "documents":
        subprocess.Popen(["explorer.exe", "shell:Personal"])
        return {"text": "Opened Documents."}
    if cmd == "folder":
        path = organizer.root(arg)
        folder(path)
        os.startfile(str(path))
        return {
            "text": "Opened Demo Downloads." if arg == "demo" else "Opened Downloads."
        }
    if cmd == "chrome":
        browser(chrome=True)
        return {"text": "Launched Google Chrome."}
    if cmd == "youtube":
        app = browser(
            "https://www.youtube.com/"
            + ("results?" + urlencode({"search_query": arg}) if arg else "")
        )
        return {
            "text": f"Opened YouTube in {app}"
            + (f" and searched for {arg}." if arg else ".")
        }
    if cmd == "google":
        browser("https://www.google.com/search?" + urlencode({"q": arg}))
        return {"text": f"Searched Google for {arg}."}
    if cmd == "note":
        note(arg)
        return {"text": "Saved a new note and launched Notepad.", "note": arg}
    if cmd in ("calculator", "notepad"):
        subprocess.Popen(
            [str(SYSTEM / ("calc.exe" if cmd == "calculator" else "notepad.exe"))]
        )
        return {"text": f"Launched {cmd.title()}."}
    raise ValueError("Unknown action.")
