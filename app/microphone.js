class Microphone {
  constructor() {
    this.available = document.querySelector("meta[name=asr]").content === "yes";
    this.native = !this.available;
    this.device = "";
    this.cancel = null;
  }
  settings(content, test) {
    el("b", "Microphone", content);
    const engine = el("select", "", content);
    engine.setAttribute("aria-label", "Recognition engine");
    if (this.available)
      engine.add(new Option("English · Whisper + Vosk", "vosk"));
    engine.add(new Option("Windows Speech · default microphone", "windows"));
    engine.value = this.native ? "windows" : "vosk";
    if (!this.available)
      el(
        "p",
        "Reopen Aero-AI.exe and restart to enable device selection and the input meter.",
        content,
      );
    const devices = el("select", "", content);
    devices.setAttribute("aria-label", "Microphone input");
    const refresh = async () => {
      devices.replaceChildren(new Option("Default microphone", ""));
      if (navigator.mediaDevices?.enumerateDevices) {
        const list = await navigator.mediaDevices
          .enumerateDevices()
          .catch(() => []);
        for (const d of list.filter(
          (x) =>
            x.kind === "audioinput" && x.deviceId && x.deviceId !== "default",
        )) {
          devices.add(
            new Option(d.label || "Microphone " + devices.length, d.deviceId),
          );
        }
      }
      devices.value = this.device;
    };
    refresh();
    devices.hidden = this.native;
    engine.onchange = () => {
      this.native = engine.value === "windows";
      devices.hidden = this.native;
    };
    devices.onchange = () => (this.device = devices.value);
    el(
      "p",
      "Test first to allow access and list inputs. Speak after “Listening” appears. The test never runs a command.",
      content,
    );
    btn("Test microphone", test, true, content);
  }
  async capture() {
    if (!navigator.mediaDevices?.getUserMedia || !window.AudioWorkletNode)
      throw Error(
        "Use the local app in Chrome or Edge, or select Windows Speech in Settings.",
      );
    const context = new AudioContext({ sampleRate: 16000 });
    let stream, node, timer, stop;
    const bar = $("recorder");
    try {
      await context.resume();
      $("status").textContent = "Allow microphone access in the browser…";
      stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          deviceId: this.device ? { exact: this.device } : undefined,
          channelCount: 1,
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
        },
        video: false,
      });
      await context.audioWorklet.addModule("/capture.js");
      const input = context.createMediaStreamSource(stream);
      node = new AudioWorkletNode(context, "mono-capture");
      const samples = new Int16Array(16000 * 18);
      let length = 0,
        last = 0,
        voiced = 0,
        peak = 0;
      const track = stream.getAudioTracks()[0];
      $("inputName").textContent = track.label || "Microphone";
      $("meter").value = 0;
      bar.hidden = false;
      document.body.classList.add("listening");
      $("status").textContent =
        "Listening · Speak now, then pause or click Done.";
      const completed = await new Promise((resolve, reject) => {
        stop = () => resolve(false);
        this.cancel = stop;
        $("cancelMic").onclick = stop;
        $("finishMic").onclick = () => resolve(true);
        track.onended = () =>
          reject(
            Error(
              "Your microphone disconnected. Select another input in Settings.",
            ),
          );
        timer = setTimeout(() => resolve(true), 19000);
        node.port.onmessage = (event) => {
          const pcm = event.data;
          const count = Math.min(pcm.length, samples.length - length);
          samples.set(pcm.subarray(0, count), length);
          length += count;
          let sum = 0;
          for (const x of pcm) sum += x * x;
          const rms = Math.sqrt(sum / pcm.length);
          peak = Math.max(peak, rms);
          if (rms > 175) {
            last = length;
            voiced += count;
          }
          if (length % 512 === 0)
            $("meter").value = Math.min(100, Math.sqrt(rms) * 1.75);
          if (
            length === samples.length ||
            (voiced >= 1440 && length - last > 20000) ||
            (!last && length > 128000)
          )
            resolve(true);
        };
        input.connect(node);
        node.connect(context.destination);
      });
      if (!completed) return null;
      if (peak < 75 || length < 1600)
        throw Error(
          "No clear microphone signal. Select your input under Settings → Microphone and check Windows input volume.",
        );
      const bytes = new Uint8Array(samples.buffer, 0, length * 2);
      let str = "";
      for (let i = 0; i < bytes.length; i += 8192)
        str += String.fromCharCode(...bytes.subarray(i, i + 8192));
      return btoa(str);
    } catch (e) {
      const reasons = {
        NotAllowedError:
          "Microphone access blocked. Allow it in Chrome or Edge and in Windows Settings → Privacy → Microphone → Allow desktop apps.",
        NotFoundError:
          "No microphone found. Connect one and check Windows Sound settings.",
        NotReadableError:
          "Windows cannot open the microphone. Close other audio apps or choose another input.",
        OverconstrainedError:
          "That microphone is unavailable. Select the default input in Settings.",
      };
      if (e.name === "OverconstrainedError") this.device = "";
      throw Error(
        reasons[e.name] ||
          e.message ||
          "Microphone error. Try Windows Speech in Settings.",
      );
    } finally {
      clearTimeout(timer);
      this.cancel = null;
      $("cancelMic").onclick = $("finishMic").onclick = null;
      if (node) {
        node.port.onmessage = null;
        node.disconnect();
      }
      stream?.getTracks().forEach((track) => track.stop());
      await context.close().catch(() => {});
      bar.hidden = true;
      document.body.classList.remove("listening");
    }
  }
}
