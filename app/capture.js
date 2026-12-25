// The audio context resamples input to 16 kHz. Emit mono PCM without
// connecting the input signal to the speakers.
class MonoCapture extends AudioWorkletProcessor {
  process(inputs) {
    const data = inputs[0]?.[0];
    if (data?.length) {
      const pcm = new Int16Array(data.length);
      for (let i = 0; i < data.length; i++)
        pcm[i] = Math.round(Math.max(-1, Math.min(1, data[i])) * 32767);
      this.port.postMessage(pcm, [pcm.buffer]);
    }
    return true;
  }
}
registerProcessor("mono-capture", MonoCapture);
