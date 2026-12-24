// Sentence queue for a live Ollama stream. A new turn invalidates old audio.
class LiveSpeech {
  constructor() {
    this.neural = document.querySelector("meta[name=neural]").content === "yes";
    this.speed = 1;
    this.preferNeural = this.neural;
    this.generation = 0;
    this.system = window.speechSynthesis;
    this.stop();
    // Unlock Web Audio from a user gesture before the first slow model response.
    const unlock = () => {
      if (!this.neural || !window.AudioContext) return;
      this.ctx ??= new AudioContext();
      if (this.ctx.state === "suspended") this.ctx.resume().catch(() => {});
    };
    for (const ev of ["pointerdown", "keydown"])
      document.addEventListener(ev, unlock);
  }
  label() {
    return this.preferNeural ? "Piper · US English" : "Local system voice";
  }
  status(text) {
    const elem = document.getElementById("voiceState");
    if (elem) elem.textContent = text;
  }
  stop() {
    this.generation++;
    this.abort?.abort();
    this.abort = new AbortController();
    this.system?.cancel();
    if (this.source) {
      try {
        this.source.stop();
      } catch {}
    }
    this.source = null;
    this.chunks = [];
    this.next = null;
    this.buffer = "";
    this.running = false;
    this.active = false;
    this.ended = false;
    document.getElementById("stopVoice").hidden = true;
    this.status("");
  }
  begin(on = true) {
    this.stop();
    this.active = on;
    if (on) document.getElementById("stopVoice").hidden = false;
    return this.generation;
  }
  push(id, fragment, final = false) {
    if (id !== this.generation || !this.active) return;
    this.buffer += fragment;
    while (this.buffer.length) {
      // Wait for whitespace after punctuation, so decimals can span tokens.
      const m = /[.!?]+["’”')\]]*(?=\s)|\n+/u.exec(this.buffer);
      let cut = m ? m.index + m[0].length : 0;
      if ((!cut || cut > 175) && this.buffer.length >= 175) {
        cut = this.buffer.lastIndexOf(" ", 175);
        if (cut < 55) cut = 175;
      }
      if (!cut) {
        if (!final) break;
        cut = this.buffer.length;
      }
      const part = this.buffer.slice(0, cut).trim();
      this.buffer = this.buffer.slice(cut).trimStart();
      if (part) this.chunks.push(part);
    }
    this.ended = final;
    if (!this.running) this.pump(id);
    else this.prefetch(id);
  }
  async prepare(text, id) {
    if (!this.preferNeural || !this.ctx) return { text };
    try {
      const res = await fetch("/speech", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-Arrow": document.querySelector("meta[name=session]").content,
        },
        body: JSON.stringify({ text, speed: this.speed }),
        signal: this.abort.signal,
      });
      if (!res.ok) throw Error("Speech unavailable");
      const audio = await this.ctx.decodeAudioData(await res.arrayBuffer());
      return { audio, text };
    } catch {
      if (this.generation === id) this.preferNeural = false;
      return { text };
    }
  }
  play({ audio, text }, id) {
    if (id !== this.generation) return Promise.resolve();
    if (audio && this.ctx.state === "running") {
      return new Promise((resolve) => {
        const node = this.ctx.createBufferSource();
        node.buffer = audio;
        node.connect(this.ctx.destination);
        node.onended = () => {
          node.disconnect();
          if (this.source === node) this.source = null;
          resolve();
        };
        this.source = node;
        node.start();
      });
    }
    return new Promise((resolve, reject) => {
      const voices =
        this.system
          ?.getVoices()
          .filter((v) => v.localService && /^en[-_]/i.test(v.lang)) || [];
      const voice =
        voices.find((v) => v.lang === "en-US" && /zira/i.test(v.name)) ||
        voices.find((v) => v.lang === "en-US") ||
        voices[0];
      if (!voice) {
        reject(Error("Install the neural voice or a local English voice."));
        return;
      }
      this.status("Speaking · " + voice.name);
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.voice = voice;
      utterance.lang = voice.lang;
      utterance.rate = this.speed;
      utterance.onend = resolve;
      utterance.onerror = () =>
        reject(Error("Speech paused. Click Read aloud to try again."));
      this.system.speak(utterance);
    });
  }
  prefetch(id) {
    if (!this.next && this.chunks.length && id === this.generation)
      this.next = this.prepare(this.chunks.shift(), id);
  }
  async pump(id) {
    this.running = true;
    try {
      while (this.chunks.length || this.next) {
        if (this.generation !== id) return;
        this.status("Preparing speech…");
        const pending = this.next || this.prepare(this.chunks.shift(), id);
        this.next = null;
        const unit = await pending;
        if (this.generation !== id) return;
        this.status("Speaking · " + this.label());
        const playing = this.play(unit, id);
        // Render the next sentence while the current one is playing.
        this.prefetch(id);
        await playing;
      }
      if (this.generation !== id) return;
      this.running = false;
      this.status("");
      if (this.ended) this.stop();
    } catch (e) {
      if (this.generation === id) {
        this.stop();
        this.status(e.message);
      }
    }
  }
}
