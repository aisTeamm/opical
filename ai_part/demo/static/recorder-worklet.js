// 마이크 PCM(Float32) 프레임을 메인 스레드로 넘긴다. WAV 인코딩은 app.js에서 한다.
class RecorderProcessor extends AudioWorkletProcessor {
  process(inputs) {
    const channel = inputs[0] && inputs[0][0];
    if (channel) this.port.postMessage(channel.slice(0));
    return true;
  }
}

registerProcessor('recorder', RecorderProcessor);
