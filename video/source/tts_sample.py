import sys, soundfile as sf
from kokoro_onnx import Kokoro
k = Kokoro("kokoro-v1.0.onnx", "voices-v1.0.bin")
voice, speed, out, text = sys.argv[1], float(sys.argv[2]), sys.argv[3], sys.argv[4]
lang = "en-gb" if voice[0]=="b" else "en-us"
s, sr = k.create(text, voice=voice, speed=speed, lang=lang)
sf.write(out, s, sr); print(out, round(len(s)/sr,2), sr)
