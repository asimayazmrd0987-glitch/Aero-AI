const $ = (id) => document.getElementById(id);
const glyphs = {
  mic: "M9 5a3 3 0 0 1 6 0v7a3 3 0 0 1-6 0z M5 11v1a7 7 0 0 0 14 0v-1 M12 19v3",
  audio: "M3 9h4l5-4v14l-5-4H3z M16 9q3 3 0 6 M19 6q6 6 0 12",
  mute: "M3 9h4l5-4v14l-5-4H3z M16 9l6 6 M22 9l-6 6",
  help: "M22 12a10 10 0 1 1-20 0a10 10 0 1 1 20 0 M9 9a3 3 0 1 1 4 3q-1 .5-1 2 M12 17h.01",
  power: "M12 2v10 M6 5a9 9 0 1 0 12 0",
  screen: "M4 3h16q2 0 2 2v11q0 2-2 2H4q-2 0-2-2V5q0-2 2-2 M12 18v3 M8 21h8",
  image: "M3 3h18v18H3z M3 17l6-6 4 4 3-3 5 5 M16 8h.2",
  up: "M12 20V4 M5 11l7-7 7 7",
  play: "M3 5h18v14H3z M10 9l5 3-5 3z",
  note: "M5 3h10l4 4v14H5z M9 11h6 M9 15h6 M14 3v5h5",
  folder: "M2 5h7l3 3h10v12H2z",
  new: "M13 4H4v16h16v-9 M10 14l1-4 8-8 3 3-8 8z",
  tune: "M3 7h4m4 0h10M3 17h10m4 0h4M7 7a2 2 0 1 0 4 0a2 2 0 1 0-4 0M13 17a2 2 0 1 0 4 0a2 2 0 1 0-4 0",
  close: "M6 6l12 12M18 6L6 18",
};
function icon(el, k) {
  el.querySelector("svg")?.remove();
  const ns = "http://www.w3.org/2000/svg",
    svg = document.createElementNS(ns, "svg"),
    path = document.createElementNS(ns, "path");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  path.setAttribute("d", glyphs[k]);
  svg.append(path);
  el.prepend(svg);
}
document
  .querySelectorAll("[data-icon]")
  .forEach((b) => icon(b, b.dataset.icon));
let enabled = true,
  speech = new LiveSpeech(),
  locked = false,
  models = [],
  modelError = "",
  chatModel = "",
  visionModel = "",
  auto = true;
const session = document.querySelector("meta[name=session]").content;
const historyBox = $("history"),
  dialog = $("dialog"),
  content = $("content");
async function post(path, data = {}) {
  const res = await fetch("/" + path, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Arrow": session },
    body: JSON.stringify(data),
  });
  const r = await res.json();
  if (!res.ok) throw Error(r.error || "Request failed.");
  return r;
}
function say(text, force = false) {
  const id = speech.begin(enabled || force);
  speech.push(id, text, true);
}
async function streamAnswer(data) {
  const id = speech.begin(enabled);
  const item = log("");
  item.querySelector("b").textContent = data.image ? "Aero · Screen analysis" : "Aero · Chat";
  const output = item.lastChild;
  let text = "",
    tail = "",
    done = false;
  try {
    const res = await fetch("/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Arrow": session },
      body: JSON.stringify(data),
    });
    if (!res.ok)
      throw Error((await res.json()).error || "Unable to start the model.");
    const reader = res.body.getReader(),
      decoder = new TextDecoder();
    while (!done) {
      const result = await reader.read();
      if (result.done) break;
      const rows = (
        tail + decoder.decode(result.value, { stream: true })
      ).split("\n");
      tail = rows.pop();
      for (const line of rows) {
        if (!line.trim()) continue;
        const event = JSON.parse(line);
        if (event.error) throw Error(event.error);
        if (event.text) {
          text += event.text;
          output.appendData(event.text);
          historyBox.scrollTop = historyBox.scrollHeight;
          speech.push(id, event.text);
        }
        if (event.done) done = true;
      }
    }
    if (!done || !text.trim())
      throw Error("Ollama did not finish a text answer. Check your model.");
    speech.push(id, "", true);
    response({ text, answer: true }, item);
  } catch (e) {
    if (!text) item.remove();
    if (id === speech.generation) speech.stop();
    throw e;
  }
}
function el(tag, text, parent = content) {
  const e = document.createElement(tag);
  e.textContent = text;
  parent.append(e);
  return e;
}
function btn(text, action, primary = false, parent = content) {
  const b = el("button", text, parent);
  if (primary) b.className = "primary";
  b.onclick = action;
  return b;
}
function modal(title) {
  $("heading").textContent = title;
  content.replaceChildren();
  if (!dialog.open) dialog.showModal();
}
function close() {
  dialog.close();
  content.replaceChildren();
}
$("close").onclick = close;
dialog.oncancel = () => content.replaceChildren();
function log(text, kind = "assistant") {
  $("hero").hidden = true;
  const e = el("section", "", historyBox);
  e.className = kind;
  el("b", kind === "user" ? "You" : "Aero", e);
  e.append(document.createTextNode(text));
  historyBox.scrollTop = historyBox.scrollHeight;
  return e;
}
function error(e) {
  if (e.name === "NotAllowedError" || e.name === "AbortError") return;
  close();
  log(
    e.message === "Failed to fetch"
      ? "Aero is offline. Open Aero-AI-2.exe again."
      : e.message,
    "error",
  );
  say(e.message);
}
async function job(label, task) {
  if (locked) return;
  locked = true;
  $("status").textContent = label;
  for (const id of ["run", "mic", "clear"]) $(id).disabled = true;
  try {
    await task();
  } catch (e) {
    error(e);
  } finally {
    locked = false;
    $("status").textContent = "";
    for (const id of ["run", "mic", "clear"]) $(id).disabled = false;
    document.body.classList.remove("listening");
  }
}
function response(r, existing) {
  const e = existing || log(r.text);
  if (!existing) say(r.text);
  if (r.note) el("pre", r.note, e);
  if (r.answer) {
    btn("Read aloud", () => say(r.text, true), false, e);
    btn(
      "Open answer in Notepad",
      () =>
        job("Writing…", async () =>
          response(await post("save-note", { text: r.text })),
        ),
      false,
      e,
    );
    btn(
      "Copy answer",
      async (event) => {
        try {
          await navigator.clipboard.writeText(r.text);
          event.target.textContent = "Copied";
        } catch {
          event.target.textContent = "Select the text and press Ctrl+C";
        }
      },
      false,
      e,
    );
  }
  if (r.plan) {
    modal(r.undo ? "Review undo" : "Review file moves");
    el("b", r.scope === "demo" ? "Demo Downloads" : "Your Windows Downloads");
    el(
      "p",
      r.text +
        " Only unchanged files will move. Existing files will be skipped.",
    );
    const list = el("ul", "");
    for (const item of r.items)
      el(
        "li",
        r.undo
          ? item.group + " / " + item.name + " → Original folder"
          : item.name + " → " + item.group,
        list,
      );
    btn(
      r.undo ? "Restore files" : "Move " + r.items.length + " files",
      () => {
        close();
        job("Updating files…", async () =>
          response(await post("apply", { token: r.plan })),
        );
      },
      true,
    );
    btn("Cancel", () => {
      close();
      log("Canceled. No files were moved.");
    });
  }
  if (r.done)
    btn(
      "Open folder",
      () =>
        execute(
          "Open " + (r.scope === "demo" ? "demo downloads" : "downloads"),
        ),
      false,
      e,
    );
  historyBox.scrollTop = historyBox.scrollHeight;
}
async function refresh() {
  try {
    models = (await post("models")).models;
    modelError = "";
  } catch {
    models = [];
    modelError =
      "No running Ollama detected. Aero can download it for you.";
  }

  if (!models.includes(visionModel))
    visionModel =
      models.find((m) => /moondream|llava|vision|vl[:\-]|gemma3:4b/i.test(m)) ||
      models[0] ||
      "";
  if (!models.includes(chatModel))
    chatModel = models.find((m) => m !== visionModel) || models[0] || "";
  if (!$("models")) return;
  $("models").classList.toggle("online", !!models.length);
  $("mstatus").textContent = models.length
    ? "Ollama · " + models.length
    : "Desktop mode";
}
let setupState={busy:false,message:""};
async function checkSetup() {
  try {
    const previous=setupState;
    setupState=await post("alive");
    if(previous.busy && !setupState.busy) await refresh();
    if(dialog.open && $("heading").textContent==="Local models"){
      if(previous.busy !== setupState.busy) modelSettings();
      else if($("downloadProgress")) $("downloadProgress").textContent=setupState.message;
    }
  } catch {}
  setTimeout(checkSetup,setupState.busy?1500:12000);
}
checkSetup();
function modelSettings() {
  modal("Local models");
  el(
    "p",
    "Desktop commands work without Ollama. For AI questions and screen analysis, choose a download below or use your existing local models.",
  );
  if (!models.length)
    el(
      "p",
      modelError ||
        "Choose a model to get started.",
    );
  const downloads=[["Chat · 400 MB","qwen2.5:0.5b"],["Vision · 1.7 GB","moondream:1.8b"]].filter(x=>!models.includes(x[1]));
  if(downloads.length) el("p","Optional · Windows 10 22H2 or newer. Allow 8 GB free. Aero downloads Ollama from GitHub once if needed (1.8 GB), then gets the selected model. Keep Aero open.");
  el("p",setupState.message).id="downloadProgress";
  for(const [label,id] of downloads) {
    const control=btn("Download "+label,async()=>{
      if(!confirm("Download "+id+" and the local Ollama engine if needed?"))return;
      try {
        setupState=await post("setup-model",{model:id});
        if(dialog.open)modelSettings();
      } catch(e){error(e);}
    });
    control.disabled=setupState.busy;
  }
  for (const [label, chosen, cb] of [
    ["Chat model", chatModel, (v) => (chatModel = v)],
    ["Vision model", visionModel, (v) => (visionModel = v)],
  ]) {
    if (!models.length) break;
    const l = el("label", label);
    const select = el("select", "", l);
    for (const m of models) select.add(new Option(m, m));
    select.value = chosen;
    select.onchange = () => cb(select.value);
  }
  btn(
    "Refresh models",
    async (e) => {
      e.target.disabled = true;
      await refresh();
      if (dialog.open) modelSettings();
    },
    true,
  );
  el(
    "p",
    "Model selections last for this session. Only the local Ollama endpoint is used.",
  );
}
function screenDialog(
  question = "Explain what is visible. If there is an error, explain how to fix it.",
) {
  modal("Explain my screen");
  el(
    "p",
    "Choose a single window or upload a screenshot. Hide private details first. You can review the image before analysis.",
  );
  btn("Choose a window or screen", () => capture(question), true);
  btn("Choose an image", () => pick(question));
}
async function capture(q) {
  let stream;
  try {
    stream = await navigator.mediaDevices.getDisplayMedia({
      video: true,
      audio: false,
    });
    const video = document.createElement("video");
    video.muted = true;
    video.srcObject = stream;
    await video.play();
    if (video.requestVideoFrameCallback)
      await Promise.race([
        new Promise((resolve) => video.requestVideoFrameCallback(resolve)),
        new Promise((resolve) => setTimeout(resolve, 1000)),
      ]);
    preview(video, video.videoWidth, video.videoHeight, q);
  } catch (e) {
    error(e);
  } finally {
    stream?.getTracks().forEach((t) => t.stop());
  }
}
function pick(
  q = "Explain this screenshot. Identify any errors and suggest a fix.",
) {
  $("pick").value = "";
  $("pick").onchange = async () => {
    const f = $("pick").files[0];
    if (!f) return;
    try {
      if (
        f.size > 12000000 ||
        !["image/png", "image/jpeg", "image/webp"].includes(f.type)
      )
        throw Error("Choose a PNG, JPEG or WebP image under 12 MB.");
      const image = await createImageBitmap(f);
      preview(image, image.width, image.height, q);
      image.close();
    } catch (e) {
      error(e);
    }
  };
  $("pick").click();
}
function preview(image, w, h, q) {
  if (!w || !h)
    throw Error("Could not read that window. Try a screenshot instead.");
  const ratio = Math.min(1, 1600 / Math.max(w, h)),
    c = document.createElement("canvas");
  c.width = Math.max(1, Math.round(w * ratio));
  c.height = Math.max(1, Math.round(h * ratio));
  c.getContext("2d").drawImage(image, 0, 0, c.width, c.height);
  const data = c.toDataURL("image/jpeg", 0.92);
  modal("Review screenshot");
  el("img", "").src = data;
  const question = el("textarea", q);
  question.maxLength = 2000;
  question.rows = 3;
  if (!visionModel) {
    el("p", "Choose a local vision model first, then capture again.");
    btn("Models", modelSettings);
    return;
  }
  el(
    "p",
    "Only this image and question go to " + visionModel + " on this computer.",
  );
  btn(
    "Analyze locally",
    () => {
      const text = question.value;
      close();
      log(text, "user");
      job("Analyzing the snapshot locally…", async () =>
        streamAnswer({
          model: visionModel,
          image: data.split(",")[1],
          question: text,
        }),
      );
    },
    true,
  );
  btn("Discard", close);
}
function execute(t) {
  const text = t.trim();
  if (!text || locked) return;
  close();
  $("review").hidden = true;
  $("command").value = "";
  speech.stop();
  log(text, "user");
  job("Working…", async () => {
    const result = await post("command", { text, model:chatModel });
    if(result.approval){
      modal("Review actions");
      el("p","Check each step before running it. Searches go to the selected website. I’ll stop if a step fails.");
      const list=el("ol","");
      for(const step of result.steps)el("li",step,list);
      btn("Run actions",()=>{close();job("Running approved actions…",async()=>response(await post("approve-actions",{token:result.approval})));},true);
      btn("Cancel",()=>{close();log("Canceled. Nothing ran.");});
      return;
    }
    if (result.request === "screen") {
      say("Choose the window you would like me to explain.");
      screenDialog(result.question);
      return;
    }
    if (result.request === "chat") {
      if (!chatModel) {
        $("status").textContent = "Checking Ollama…";
        await refresh();
      }
      if (!chatModel) {
        const item = log(
          "This needs a local chat model, or try a command from the list.",
        );
        say("Please select a local chat model first.");
        btn("View commands", help, false, item);
        btn("Set up AI", modelSettings, false, item);
        historyBox.scrollTop = historyBox.scrollHeight;
        return;
      }
      $("status").textContent = "Asking " + chatModel + " locally…";
      await streamAnswer({ model: chatModel, question: text });
      return;
    }
    response(result);
  });
}
const micInput = new Microphone();
if (!micInput.available)
  $("status").textContent =
    "Windows Speech mode · Reopen Aero-AI-2.exe for offline microphone controls.";
const displayName = document.querySelector("#hero strong").textContent;
const greeting =
  displayName === "there."
    ? "Hello!"
    : "Hello, " + displayName.slice(0, -1) + "!";
async function listen(test = false) {
  if (locked || dialog.open) return;
  speech.stop();
  $("review").hidden = true;
  const draft = $("command").value;
  let heard = "";
  await job("Starting microphone…", async () => {
    let result;
    if (micInput.native) {
      $("status").textContent =
        "Windows Speech · Speak once after initialization…";
      result = await post("listen");
    } else {
      const pcm = await micInput.capture();
      if (!pcm) return;
      $("status").textContent = "Recognizing locally…";
      result = await post("transcribe", { pcm });
    }
    if (test) {
      log(
        "Microphone test · I heard “" + result.heard + "”. No command was run.",
      );
      return;
    }
    if ($("command").value !== draft || draft.trim() || dialog.open) {
      log(
        "I heard “" +
          result.heard +
          "”. I kept your draft and did not run the command.",
      );
      return;
    }
    if (auto && !result.review && result.confidence >= 0.62) {
      heard = result.heard;
      return;
    }
    $("command").value = result.heard;
    $("heardText").textContent =
      "I heard “" + result.heard + "”. Edit below or press Run.";
    $("review").hidden = false;
    $("command").focus();
  });
  if (heard) execute(heard);
}
$("retryMic").onclick = () => {
  $("command").value = "";
  listen();
};
$("approve").onclick = () => execute($("command").value);
function files() {
  modal("Organize files");
  el(
    "p",
    "Start with seven sample files. Demo Downloads is separate from your Windows Downloads folder.",
  );
  for (const [name, scope, phrase] of [
    ["Demo Downloads", "demo", "demo downloads"],
    ["Windows Downloads", "downloads", "my downloads"],
  ]) {
    el("b", name);
    btn("Open folder", () => execute("Open " + phrase));
    btn("Preview organization", () => execute("Organize " + phrase), true);
    btn("Undo last batch", () => execute("Undo " + phrase));
    btn("Finish batch and forget undo", () => {
      if (
        confirm(
          "Remove the undo record for " +
            name +
            "? Files will stay where they are.",
        )
      ) {
        close();
        job("Finishing…", async () =>
          response(await post("finish", { scope })),
        );
      }
    });
  }
}
function help() {
  modal("Try a command");
  el(
    "p",
    "Click any example to run it. Press Ctrl + Space while Aero is in focus to speak once.",
  );
  for (const c of [
    "What is the time?",
    "Open YouTube",
    "Open the MrBeast channel",
    "Open This PC",
    "Open G drive and go to Movies",
    "Open the first video",
    "Scroll down",
    "Go back",
    "Hello Aero",
    "Open Google Chrome",
    "Search YouTube for Excel tutorials",
    "Search Google for Excel shortcuts",
    "Open Notepad and write a meeting agenda",
    "Open Notepad and write Remember to send the slides",
    "Open Calculator",
    "Open demo downloads",
    "Organize demo downloads",
    "Undo demo downloads",
    "Explain what is on my screen",
    "Explain this error message",
  ])
    btn(c, () => execute(c));
}
$("settings").onclick = () => {
  modal("Settings");
  const memoryLabel=el("label","Remember chats after restart ");
  const keep=el("input","",memoryLabel);
  keep.type="checkbox";
  keep.checked=saveChats;
  keep.onchange=async()=>{
    try{saveChats=(await post("memory",{mode:keep.checked?"on":"off"})).enabled;}
    catch(e){keep.checked=saveChats;error(e);}
  };
  el("p","Aero uses recent chat turns for context. Save up to eight exchanges under your Windows account. New session clears them. Screenshots and microphone audio are excluded.");
  el("p","Aero uses a separate browser for web actions. Finish consent prompts there. Use the power button to close Aero and its browser.");
  micInput.settings(content, () => {
    close();
    listen(true);
  });
  el("b", "Voice · English (United States)");
  el(
    "p",
    "Aero reads answers as sentences arrive. The microphone listens once per click. Press Escape to stop the voice without interrupting the text.",
  );
  const mode = el("select", "");
  mode.setAttribute("aria-label", "Speech engine");
  if (speech.neural)
    mode.add(new Option("Piper · US English (local)", "neural"));
  mode.add(new Option("Local Windows voice", "system"));
  mode.value = speech.preferNeural ? "neural" : "system";
  mode.onchange = () => {
    speech.stop();
    speech.preferNeural = mode.value === "neural";
  };
  if (!speech.neural)
    el("p", "Reopen Aero-AI-2.exe, then restart Aero to enable neural speech.");
  const speedLabel = el("label", "Voice speed");
  const speed = el("input", "", speedLabel);
  speed.type = "range";
  speed.min = "0.75";
  speed.max = "1.35";
  speed.step = "0.05";
  speed.value = speech.speed;
  const rate = el("span", speech.speed.toFixed(2) + "×", speedLabel);
  speed.oninput = () => {
    speech.speed = Number(speed.value);
    rate.textContent = speech.speed.toFixed(2) + "×";
  };
  const label = el("label", "Run confident speech matches automatically ");
  const check = el("input", "", label);
  check.type = "checkbox";
  check.checked = auto;
  check.onchange = () => (auto = check.checked);
  btn("Play welcome", () => say(greeting + " What can I help you with today?"));
  btn("Test voice", () =>
    say(
      "The current time is " +
        new Date().toLocaleTimeString("en-US", {
          hour: "numeric",
          minute: "2-digit",
        }),
      true,
    ),
  );
  btn("Local models", modelSettings);
  btn("Command list", help);
  btn("Organize files", files);
};
$("composer").onsubmit = (e) => {
  e.preventDefault();
  execute($("command").value);
};
$("command").onkeydown = (e) => {
  if (e.key === "Enter" && !e.shiftKey && !e.isComposing) {
    e.preventDefault();
    execute(e.target.value);
  }
};
document.onkeydown = (e) => {
  if (e.ctrlKey && e.code === "Space" && !e.repeat) {
    e.preventDefault();
    listen();
  }
};
$("mic").onclick = () => listen();
$("files").onclick = files;
$("models").onclick = modelSettings;
$("help").onclick = help;
$("orb").onclick = () => say(greeting + " What can I help you with today?");
$("sound").onclick = () => {
  enabled = !enabled;
  icon($("sound"), enabled ? "audio" : "mute");
  $("sound").title = enabled ? "Mute live speech" : "Enable live speech";
  speech.stop();
};
$("stopVoice").onclick = () => speech.stop();
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") {
    speech.stop();
    micInput.cancel?.();
  }
});
let saveChats=false;
post("memory").then(r=>{
 saveChats=r.enabled;
 if(saveChats && !historyBox.children.length)for(const m of r.history)log(m.content,m.role);
}).catch(()=>{});
$("clear").onclick = async () => {
  if(locked)return;
  speech.stop();
  historyBox.replaceChildren();
  $("review").hidden = true;
  $("command").value = "";
  $("hero").hidden = false;
  await job("Clearing conversation…",()=>post("memory",{mode:"clear"}));
};
$("screen").onclick = () => screenDialog();
$("upload").onclick = () => pick();
document
  .querySelectorAll("[data-command]")
  .forEach((b) => (b.onclick = () => execute(b.dataset.command)));
$("off").onclick = async () => {
  if (confirm("Stop Aero AI?")) {
    try {
      await post("shutdown");
      speech.stop();
      document.body.replaceChildren();
      el("p", "Aero is stopped. You can close this window.", document.body);
    } catch (e) {
      error(e);
    }
  }
};
async function discoverAtStartup(remaining = 12) {
  if (!$("models")) return;
  await refresh();
  if (!$("models")) return;
  if (dialog.open && $("heading").textContent === "Local models")
    modelSettings();
  if (modelError && remaining > 1) {
    await new Promise((resolve) => setTimeout(resolve, 5000));
    return discoverAtStartup(remaining - 1);
  }
}
discoverAtStartup();
