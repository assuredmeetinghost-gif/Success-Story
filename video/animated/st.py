import sherpa_onnx, numpy as np
S="/tmp/claude-0/-home-user-Success-Story/fb5850c8-937e-573b-89a2-9b3d3500faa0/scratchpad/tts2/sherpa-onnx-supertonic-3-tts-int8-2026-05-11/"
_t=None
def tts():
    global _t
    if _t is None:
        mc=sherpa_onnx.OfflineTtsModelConfig(supertonic=sherpa_onnx.OfflineTtsSupertonicModelConfig(
            duration_predictor=S+"duration_predictor.int8.onnx", text_encoder=S+"text_encoder.int8.onnx",
            vector_estimator=S+"vector_estimator.int8.onnx", vocoder=S+"vocoder.int8.onnx", tts_json=S+"tts.json",
            unicode_indexer=S+"unicode_indexer.bin", voice_style=S+"voice.bin"), num_threads=4)
        _t=sherpa_onnx.OfflineTts(sherpa_onnx.OfflineTtsConfig(model=mc))
    return _t
def say(text, sid=6, speed=0.92, steps=12):
    g=sherpa_onnx.GenerationConfig(); g.sid=sid; g.num_steps=steps; g.speed=speed; g.extra["lang"]="en"
    a=tts().generate(text,g); return np.array(a.samples,dtype=np.float32), a.sample_rate
