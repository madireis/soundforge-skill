"""Pure-Python standard-library DSP synthesis, mastering, analysis, and PNG waveform rendering."""
from __future__ import annotations

import math
import os
import random
import struct
import wave
import zlib
from pathlib import Path
from typing import Any

SAMPLE_RATE = 44100


def _clamp(x: float, lo: float = -1.0, hi: float = 1.0) -> float:
    return lo if x < lo else (hi if x > hi else x)


def _adsr(t: float, dur: float, a: float, d: float, s: float, r: float) -> float:
    if t < 0.0 or t > dur:
        return 0.0
    if a > 0 and t < a:
        return t / a
    rel_start = max(a + d, dur - r)
    if t < a + d and d > 0:
        return 1.0 - (1.0 - s) * ((t - a) / d)
    if t >= rel_start and r > 0:
        level = s if rel_start >= a + d else 1.0
        return max(0.0, level * (1.0 - (t - rel_start) / r))
    return s


def read_wav(path: str | os.PathLike) -> tuple[list[float], int]:
    """Read a 16-bit PCM WAV file into mono normalized floats [-1.0, 1.0]."""
    with wave.open(str(path), "rb") as wf:
        ch = wf.getnchannels()
        sw = wf.getsampwidth()
        sr = wf.getframerate()
        nframes = wf.getnframes()
        raw = wf.readframes(nframes)
    if sw != 2:
        raise ValueError(f"Only 16-bit PCM WAV is supported natively (got {sw * 8}-bit).")
    vals = struct.unpack(f"<{nframes * ch}h", raw)
    if ch == 1:
        return [v / 32768.0 for v in vals], sr
    mono = []
    for i in range(0, len(vals), ch):
        mono.append(sum(vals[i : i + ch]) / (ch * 32768.0))
    return mono, sr


def write_wav(path: str | os.PathLike, samples: list[float], sample_rate: int = SAMPLE_RATE) -> dict[str, Any]:
    """Write normalized float samples [-1.0, 1.0] to a 16-bit mono WAV file."""
    p = Path(path).resolve()
    p.parent.mkdir(parents=True, exist_ok=True)
    pcm = [int(_clamp(s) * 32767.0) for s in samples]
    raw = struct.pack(f"<{len(pcm)}h", *pcm)
    with wave.open(str(p), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(raw)
    return {
        "path": str(p),
        "bytes": p.stat().st_size,
        "samples": len(samples),
        "sample_rate": sample_rate,
        "duration_s": round(len(samples) / sample_rate, 4),
    }


def lowpass(samples: list[float], cutoff_hz: float, sr: int = SAMPLE_RATE) -> list[float]:
    rc = 1.0 / (2.0 * math.pi * max(20.0, cutoff_hz))
    dt = 1.0 / sr
    alpha = dt / (rc + dt)
    out: list[float] = []
    y = 0.0
    for x in samples:
        y = y + alpha * (x - y)
        out.append(y)
    return out


def highpass(samples: list[float], cutoff_hz: float, sr: int = SAMPLE_RATE) -> list[float]:
    rc = 1.0 / (2.0 * math.pi * max(20.0, cutoff_hz))
    dt = 1.0 / sr
    alpha = rc / (rc + dt)
    out: list[float] = []
    y = 0.0
    prev_x = 0.0
    for x in samples:
        y = alpha * (y + x - prev_x)
        prev_x = x
        out.append(y)
    return out


def bitcrush(samples: list[float], bits: int = 6, downsample: int = 4) -> list[float]:
    levels = max(2, (1 << max(2, min(14, bits))) - 1)
    step = max(1, downsample)
    out: list[float] = []
    held = 0.0
    for i, x in enumerate(samples):
        if i % step == 0:
            held = round(x * levels) / levels
        out.append(held)
    return out


def compress(samples: list[float], threshold_db: float = -16.0, ratio: float = 4.0) -> list[float]:
    thresh = 10.0 ** (threshold_db / 20.0)
    out: list[float] = []
    for x in samples:
        mag = abs(x)
        if mag > thresh:
            excess = mag - thresh
            compressed = thresh + excess / max(1.0, ratio)
            out.append(math.copysign(compressed, x))
        else:
            out.append(x)
    return out


def normalize(samples: list[float], target_rms_db: float = -16.0, peak_ceiling_db: float = -1.0) -> list[float]:
    if not samples:
        return []
    # Remove DC offset first
    mean = sum(samples) / len(samples)
    centered = [s - mean for s in samples]
    rms = math.sqrt(sum(s * s for s in centered) / len(centered))
    if rms < 1e-9:
        return centered
    target_rms = 10.0 ** (target_rms_db / 20.0)
    gain = target_rms / rms
    peak_limit = 10.0 ** (peak_ceiling_db / 20.0)
    max_after = max(abs(s * gain) for s in centered)
    if max_after > peak_limit and max_after > 0:
        gain *= peak_limit / max_after
    return [_clamp(s * gain, -peak_limit, peak_limit) for s in centered]


def trim_silence(samples: list[float], threshold_db: float = -45.0, pad_samples: int = 220) -> list[float]:
    if not samples:
        return []
    thresh = 10.0 ** (threshold_db / 20.0)
    start = 0
    while start < len(samples) and abs(samples[start]) < thresh:
        start += 1
    end = len(samples) - 1
    while end > start and abs(samples[end]) < thresh:
        end -= 1
    if start >= end:
        return samples
    return samples[max(0, start - pad_samples) : min(len(samples), end + pad_samples + 1)]


def fade(samples: list[float], fade_in_ms: float = 10.0, fade_out_ms: float = 25.0, sr: int = SAMPLE_RATE) -> list[float]:
    n = len(samples)
    if n == 0:
        return []
    fi = min(n, int(sr * fade_in_ms / 1000.0))
    fo = min(n, int(sr * fade_out_ms / 1000.0))
    out = list(samples)
    for i in range(fi):
        out[i] *= i / max(1, fi)
    for i in range(fo):
        out[n - 1 - i] *= i / max(1, fo)
    return out


PRESETS: dict[str, dict[str, str]] = {
    "ui-click": {"category": "UI", "description": "Crisp tactile micro-click for buttons & switches (55ms)"},
    "ui-pop": {"category": "UI", "description": "Warm upward bubble pop for messages & chips (95ms)"},
    "ui-hover": {"category": "UI", "description": "Subtle soft tick for hover focus feedback (35ms)"},
    "ui-success": {"category": "UI", "description": "Clean major-triad harmonic chime for completed actions (420ms)"},
    "ui-error": {"category": "UI", "description": "Muted descending minor-second alert tone (320ms)"},
    "ui-toggle": {"category": "UI", "description": "Mechanical two-stage switch snap (70ms)"},
    "game-coin": {"category": "Game", "description": "Bright arcade B5->E6 coin pickup arpeggio (340ms)"},
    "game-laser": {"category": "Game", "description": "Fast exponential sci-fi pew frequency sweep (220ms)"},
    "game-jump": {"category": "Game", "description": "Elastic upward pitch slide for platformer jumps (210ms)"},
    "game-hit": {"category": "Game", "description": "Punchy low-end thump + filtered noise impact (190ms)"},
    "game-powerup": {"category": "Game", "description": "Rising 4-note heroic power-up fanfare (560ms)"},
    "ambient-pad": {"category": "Atmosphere", "description": "Lush detuned fifths warm synth pad with slow swell (1.6s)"},
}


def synthesize_preset(preset: str, sr: int = SAMPLE_RATE, seed: int = 42) -> list[float]:
    if preset not in PRESETS:
        raise ValueError(f"Unknown preset '{preset}'. Available: {', '.join(PRESETS.keys())}")
    rng = random.Random(seed)

    def make(dur: float, fn) -> list[float]:
        n = int(sr * dur)
        return [fn(i / sr, dur) for i in range(n)]

    if preset == "ui-click":
        raw = make(0.055, lambda t, d: (
            math.sin(2 * math.pi * (1900 * math.exp(-t * 55) + 280) * t) * 0.7
            + (rng.uniform(-1, 1) * 0.35 * math.exp(-t * 95))
        ) * math.exp(-t * 68))
        return normalize(highpass(raw, 180, sr), -15.0, -1.5)

    if preset == "ui-pop":
        phase = 0.0
        out = []
        n = int(sr * 0.095)
        for i in range(n):
            t = i / sr
            freq = 320.0 + 480.0 * (1.0 - math.exp(-t * 42.0))
            phase += 2 * math.pi * freq / sr
            env = _adsr(t, 0.095, 0.004, 0.04, 0.15, 0.045)
            out.append(math.sin(phase) * env)
        return normalize(out, -15.0, -1.5)

    if preset == "ui-hover":
        raw = make(0.035, lambda t, d: math.sin(2 * math.pi * 1250 * t) * math.exp(-t * 115))
        return normalize(raw, -22.0, -6.0)

    if preset == "ui-success":
        notes = [(0.0, 523.25), (0.075, 659.25), (0.15, 783.99)]
        dur = 0.44
        n = int(sr * dur)
        out = [0.0] * n
        for start, freq in notes:
            for i in range(int(start * sr), n):
                t = (i / sr) - start
                env = math.exp(-t * 8.5) * min(1.0, t / 0.006)
                out[i] += (math.sin(2 * math.pi * freq * t) + 0.25 * math.sin(4 * math.pi * freq * t)) * env * 0.38
        return normalize(fade(out, 3, 25, sr), -15.0, -1.0)

    if preset == "ui-error":
        notes = [(0.0, 293.66), (0.11, 246.94)]
        dur = 0.32
        n = int(sr * dur)
        out = [0.0] * n
        for start, freq in notes:
            for i in range(int(start * sr), min(n, int((start + 0.19) * sr))):
                t = (i / sr) - start
                env = math.exp(-t * 11.0) * min(1.0, t / 0.005)
                # Soft triangle + sine
                tri = (2.0 / math.pi) * math.asin(math.sin(2 * math.pi * freq * t))
                out[i] += (0.65 * math.sin(2 * math.pi * freq * t) + 0.35 * tri) * env * 0.55
        return normalize(lowpass(out, 1800, sr), -16.0, -1.5)

    if preset == "ui-toggle":
        raw = make(0.07, lambda t, d: (
            (math.sin(2 * math.pi * 1400 * t) * math.exp(-t * 95))
            + (0.65 * math.sin(2 * math.pi * 2200 * max(0.0, t - 0.022)) * math.exp(-max(0.0, t - 0.022) * 110) if t > 0.022 else 0.0)
        ))
        return normalize(raw, -16.0, -1.5)

    if preset == "game-coin":
        dur = 0.34
        n = int(sr * dur)
        out = []
        for i in range(n):
            t = i / sr
            freq = 987.77 if t < 0.085 else 1318.51
            env = math.exp(-max(0.0, t - 0.085) * 9.0) if t >= 0.085 else 1.0
            s = math.sin(2 * math.pi * freq * t) + 0.25 * math.sin(6 * math.pi * freq * t)
            out.append(s * env)
        return normalize(fade(out, 2, 20, sr), -14.0, -1.0)

    if preset == "game-laser":
        phase = 0.0
        out = []
        dur = 0.22
        for i in range(int(sr * dur)):
            t = i / sr
            freq = 1600.0 * math.exp(-t * 13.5) + 140.0
            phase += 2 * math.pi * freq / sr
            saw = 2.0 * ((phase / (2 * math.pi)) % 1.0) - 1.0
            env = math.exp(-t * 10.0) * min(1.0, t / 0.003)
            out.append((0.6 * math.sin(phase) + 0.4 * saw) * env)
        return normalize(lowpass(out, 4200, sr), -14.0, -1.0)

    if preset == "game-jump":
        phase = 0.0
        out = []
        dur = 0.21
        for i in range(int(sr * dur)):
            t = i / sr
            freq = 210.0 + 520.0 * (t / dur) ** 0.75
            phase += 2 * math.pi * freq / sr
            env = _adsr(t, dur, 0.006, 0.06, 0.65, 0.08)
            out.append((0.75 * math.sin(phase) + 0.25 * (1.0 if math.sin(phase) >= 0 else -1.0)) * env)
        return normalize(lowpass(out, 3200, sr), -14.0, -1.0)

    if preset == "game-hit":
        phase = 0.0
        out = []
        dur = 0.19
        for i in range(int(sr * dur)):
            t = i / sr
            freq = 165.0 * math.exp(-t * 18.0) + 42.0
            phase += 2 * math.pi * freq / sr
            body = math.sin(phase) * math.exp(-t * 16.0)
            crack = rng.uniform(-1, 1) * math.exp(-t * 36.0) * 0.75
            out.append(body + crack)
        return normalize(lowpass(out, 2400, sr), -12.0, -1.0)

    if preset == "game-powerup":
        notes = [440.0, 554.37, 659.25, 880.0]
        dur = 0.56
        n = int(sr * dur)
        out = [0.0] * n
        for idx, freq in enumerate(notes):
            start = idx * 0.095
            for i in range(int(start * sr), n):
                t = (i / sr) - start
                env = math.exp(-t * 6.5) * min(1.0, t / 0.005)
                out[i] += (math.sin(2 * math.pi * freq * t) + 0.3 * math.sin(4 * math.pi * freq * t)) * env * 0.35
        return normalize(fade(out, 4, 30, sr), -14.0, -1.0)

    # ambient-pad
    freqs = [220.0, 221.1, 329.63, 330.9, 440.0]
    dur = 1.6
    n = int(sr * dur)
    out = []
    for i in range(n):
        t = i / sr
        env = _adsr(t, dur, 0.38, 0.25, 0.75, 0.55)
        val = sum(math.sin(2 * math.pi * f * t) for f in freqs) / len(freqs)
        out.append(val * env)
    return normalize(lowpass(out, 1900, sr), -18.0, -2.0)


def inspect_samples(samples: list[float], sr: int = SAMPLE_RATE) -> dict[str, Any]:
    n = len(samples)
    if n == 0:
        return {"samples": 0, "duration_s": 0.0, "silent": True, "clipped_samples": 0}
    mean = sum(samples) / n
    rms = math.sqrt(sum(s * s for s in samples) / n)
    peak = max(abs(s) for s in samples)
    rms_db = round(20.0 * math.log10(max(rms, 1e-9)), 2)
    peak_db = round(20.0 * math.log10(max(peak, 1e-9)), 2)
    clipped = sum(1 for s in samples if abs(s) >= 0.999)
    silent_frames = sum(1 for s in samples if abs(s) < 0.003)
    return {
        "samples": n,
        "sample_rate": sr,
        "duration_s": round(n / sr, 4),
        "rms_dbfs": rms_db,
        "true_peak_dbfs": peak_db,
        "crest_factor_db": round(peak_db - rms_db, 2),
        "dc_offset": round(mean, 6),
        "clipped_samples": clipped,
        "silence_ratio": round(silent_frames / n, 3),
    }


def verify_audio(path: str | os.PathLike) -> dict[str, Any]:
    samples, sr = read_wav(path)
    stats = inspect_samples(samples, sr)
    issues = []
    if stats["samples"] == 0 or stats["rms_dbfs"] < -55.0:
        issues.append("Audio appears silent (RMS < -55 dBFS)")
    if stats["clipped_samples"] > 0:
        issues.append(f"Clipping detected ({stats['clipped_samples']} sample(s) >= 0 dBFS)")
    if stats["true_peak_dbfs"] > -0.3:
        issues.append(f"True peak too hot ({stats['true_peak_dbfs']} dBFS; keep <= -0.5 dBFS)")
    if abs(stats["dc_offset"]) > 0.02:
        issues.append(f"Significant DC offset ({stats['dc_offset']})")
    return {
        "ok": len(issues) == 0,
        "path": str(Path(path).resolve()),
        "stats": stats,
        "issues": issues,
    }


def _write_png_rgb(path: Path, width: int, height: int, pixels: bytearray) -> int:
    """Zero-dependency pure-Python PNG encoder using zlib + struct."""
    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    raw_rows = bytearray()
    stride = width * 3
    for y in range(height):
        raw_rows.append(0)  # Filter type 0 (None)
        raw_rows.extend(pixels[y * stride : (y + 1) * stride])

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(raw_rows), 6)) + chunk(b"IEND", b"")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)
    return len(png)


def render_waveform_png(wav_path: str | os.PathLike, out_png: str | os.PathLike, width: int = 900, height: int = 280) -> dict[str, Any]:
    """Render a dark-mode peak + RMS waveform verification PNG with zero external libs."""
    samples, sr = read_wav(wav_path)
    stats = inspect_samples(samples, sr)
    pixels = bytearray(width * height * 3)

    # Fill dark background (#0b101b)
    bg = (11, 16, 27)
    for i in range(0, len(pixels), 3):
        pixels[i] = bg[0]
        pixels[i + 1] = bg[1]
        pixels[i + 2] = bg[2]

    def set_px(x: int, y: int, rgb: tuple[int, int, int]) -> None:
        if 0 <= x < width and 0 <= y < height:
            idx = (y * width + x) * 3
            pixels[idx], pixels[idx + 1], pixels[idx + 2] = rgb

    mid = height // 2
    # Horizontal subtle grid lines (0 dB, -6 dB, center)
    grid = (26, 36, 56)
    for y in (20, mid - (mid - 20) // 2, mid, mid + (mid - 20) // 2, height - 20):
        for x in range(16, width - 16):
            set_px(x, y, grid)

    plot_w = width - 32
    n = len(samples)
    if n > 0:
        for px in range(plot_w):
            s0 = int(px * n / plot_w)
            s1 = max(s0 + 1, int((px + 1) * n / plot_w))
            seg = samples[s0:s1]
            hi = max(seg)
            lo = min(seg)
            rms = math.sqrt(sum(v * v for v in seg) / len(seg))
            clipped = any(abs(v) >= 0.999 for v in seg)

            x = 16 + px
            y_top = int(mid - hi * (mid - 22))
            y_bot = int(mid - lo * (mid - 22))
            peak_col = (248, 113, 113) if clipped else (56, 189, 248)  # red if clipped, cyan otherwise
            for y in range(min(y_top, y_bot), max(y_top, y_bot) + 1):
                set_px(x, y, peak_col)

            y_rtop = int(mid - rms * (mid - 22))
            y_rbot = int(mid + rms * (mid - 22))
            rms_col = (52, 211, 153)  # emerald RMS core
            for y in range(min(y_rtop, y_rbot), max(y_rtop, y_rbot) + 1):
                set_px(x, y, rms_col)

    out_p = Path(out_png).resolve()
    size = _write_png_rgb(out_p, width, height, pixels)
    return {"ok": True, "path": str(out_p), "bytes": size, "width": width, "height": height, "stats": stats}
