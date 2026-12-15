import json
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from soundforge.dsp import PRESETS, render_waveform_png, synthesize_preset, verify_audio, write_wav

samples_dir = ROOT / "samples"
samples_dir.mkdir(exist_ok=True)

t0 = time.perf_counter()
verified = 0
with tempfile.TemporaryDirectory() as td:
    for preset in PRESETS:
        out_wav = (samples_dir / f"{preset}.wav") if preset in {"ui-click", "ui-success", "game-coin", "game-laser", "game-powerup", "ambient-pad"} else (Path(td) / f"{preset}.wav")
        s = synthesize_preset(preset)
        write_wav(out_wav, s)
        if verify_audio(out_wav)["ok"]:
            verified += 1

synth_all_ms = round((time.perf_counter() - t0) * 1000, 1)

# Render real waveform PNGs for README showcase
t1 = time.perf_counter()
wf = render_waveform_png(samples_dir / "game-powerup.wav", ROOT / "assets" / "waveform-sample.png")
waveform_ms = round((time.perf_counter() - t1) * 1000, 1)

results = {
    "measuredAt": "2026-12-15",
    "python": sys.version.split()[0],
    "runtimeDependencies": 0,
    "presetsCount": len(PRESETS),
    "presetsVerifiedZeroClip": verified,
    "synthAndVerifyAll12Ms": synth_all_ms,
    "waveformPngRenderMs": waveform_ms,
    "waveformPngKb": round(wf["bytes"] / 1024, 1),
}

(ROOT / "benchmarks" / "results.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
print(json.dumps(results, indent=2))
