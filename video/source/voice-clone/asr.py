import sherpa_onnx, soundfile as sf, numpy as np, json
M="sherpa-onnx-whisper-small.en/small.en-"
rec = sherpa_onnx.OfflineRecognizer.from_whisper(encoder=M+"encoder.int8.onnx", decoder=M+"decoder.int8.onnx",
        tokens=M+"tokens.txt", language="en", task="transcribe", num_threads=4, tail_paddings=500)
a, sr = sf.read("user16k.wav", dtype="float32")
cfg = sherpa_onnx.VadModelConfig(); cfg.silero_vad.model="silero_vad.onnx"; cfg.silero_vad.min_silence_duration=0.35
cfg.silero_vad.min_speech_duration=0.25; cfg.silero_vad.max_speech_duration=20; cfg.sample_rate=16000
vad = sherpa_onnx.VoiceActivityDetector(cfg, buffer_size_in_seconds=400)
segs=[]
w=cfg.silero_vad.window_size
for i in range(0, len(a), w):
    vad.accept_waveform(a[i:i+w])
    while not vad.empty():
        segs.append((vad.front.start, np.array(vad.front.samples))); vad.pop()
vad.flush()
while not vad.empty(): segs.append((vad.front.start, np.array(vad.front.samples))); vad.pop()
out=[]
for st, s in segs:
    stream = rec.create_stream(); stream.accept_waveform(16000, s); rec.decode_stream(stream)
    t0=st/16000; t1=t0+len(s)/16000
    out.append({"start":round(t0,2),"end":round(t1,2),"text":stream.result.text.strip()})
    print(f"[{t0:6.1f}-{t1:6.1f}] {stream.result.text.strip()}")
json.dump(out, open("asr.json","w"), indent=1)
