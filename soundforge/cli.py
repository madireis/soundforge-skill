"""Command-line interface for SoundForge."""
from __future__ import annotations

import argparse
import json
import shutil
import sys

from . import __version__
from .dsp import (
    PRESETS,
    bitcrush,
    compress,
    fade,
    highpass,
    inspect_samples,
    lowpass,
    normalize,
    read_wav,
    render_waveform_png,
    synthesize_preset,
    trim_silence,
    verify_audio,
    write_wav,
)
from .mcp import MCP_TOOLS, start_mcp_server


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="soundforge", description="Zero-dependency local DSP sound studio & MCP server for coding agents.")
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="cmd")

    p_doc = sub.add_parser("doctor", help="Check Python environment & optional FFmpeg")
    p_doc.add_argument("--json", action="store_true")

    p_pre = sub.add_parser("presets", help="List all 12 procedural SFX presets")
    p_pre.add_argument("--json", action="store_true")

    p_syn = sub.add_parser("synth", help="Synthesize a preset WAV locally")
    p_syn.add_argument("preset", choices=list(PRESETS.keys()))
    p_syn.add_argument("--out", required=True)
    p_syn.add_argument("--seed", type=int, default=42)
    p_syn.add_argument("--dry-run", action="store_true")
    p_syn.add_argument("--json", action="store_true")

    p_mas = sub.add_parser("master", help="Trim silence, compress, fade, and loudness-normalize a WAV")
    p_mas.add_argument("input")
    p_mas.add_argument("--out", required=True)
    p_mas.add_argument("--target-rms", type=float, default=-16.0)
    p_mas.add_argument("--peak-ceiling", type=float, default=-1.0)
    p_mas.add_argument("--json", action="store_true")

    p_fx = sub.add_parser("fx", help="Apply a DSP effect to a WAV")
    p_fx.add_argument("effect", choices=["lowpass", "highpass", "bitcrush", "compress", "reverse"])
    p_fx.add_argument("input")
    p_fx.add_argument("--out", required=True)
    p_fx.add_argument("--cutoff", type=float, default=1200.0)
    p_fx.add_argument("--bits", type=int, default=6)
    p_fx.add_argument("--json", action="store_true")

    p_ins = sub.add_parser("inspect", help="Inspect WAV audio telemetry")
    p_ins.add_argument("input")
    p_ins.add_argument("--json", action="store_true")

    p_ver = sub.add_parser("verify", help="Verify zero clipping, non-silence, and peak safety")
    p_ver.add_argument("input")
    p_ver.add_argument("--json", action="store_true")

    p_wav = sub.add_parser("waveform", help="Render dark-mode peak+RMS waveform PNG (zero external libs)")
    p_wav.add_argument("input")
    p_wav.add_argument("--out", required=True)
    p_wav.add_argument("--json", action="store_true")

    sub.add_parser("contract", help="Emit machine-readable tool contract JSON")
    sub.add_parser("mcp", help="Start stdio MCP server")

    args = parser.parse_args(argv)
    if not args.cmd:
        parser.print_help()
        return 0

    if args.cmd == "mcp":
        start_mcp_server()
        return 0

    if args.cmd == "contract":
        print(json.dumps({"name": "soundforge-skill", "version": __version__, "zeroDependencies": True, "tools": MCP_TOOLS}, indent=2))
        return 0

    if args.cmd == "doctor":
        data = {
            "ok": True,
            "version": __version__,
            "python": sys.version.split()[0],
            "runtimeDependencies": 0,
            "ffmpegOptional": bool(shutil.which("ffmpeg")),
            "presetsCount": len(PRESETS),
        }
        print(json.dumps(data, indent=2) if args.json else f"soundforge v{__version__} OK · Python {data['python']} · 0 runtime deps · {len(PRESETS)} presets")
        return 0

    if args.cmd == "presets":
        if args.json:
            print(json.dumps(PRESETS, indent=2))
        else:
            for k, v in PRESETS.items():
                print(f"  {k:16s} [{v['category']:10s}] {v['description']}")
        return 0

    if args.cmd == "synth":
        if args.dry_run:
            res = {"dry_run": True, "preset": args.preset, "out": args.out}
        else:
            res = write_wav(args.out, synthesize_preset(args.preset, seed=args.seed))
        print(json.dumps(res, indent=2) if args.json else f"Synthesized {args.preset} -> {res.get('path', args.out)}")
        return 0

    if args.cmd == "master":
        s, sr = read_wav(args.input)
        s = normalize(fade(compress(trim_silence(s)), 8.0, 20.0, sr), args.target_rms, args.peak_ceiling)
        res = write_wav(args.out, s, sr)
        print(json.dumps(res, indent=2) if args.json else f"Mastered -> {res['path']} ({res['duration_s']}s)")
        return 0

    if args.cmd == "fx":
        s, sr = read_wav(args.input)
        if args.effect == "lowpass":
            s = lowpass(s, args.cutoff, sr)
        elif args.effect == "highpass":
            s = highpass(s, args.cutoff, sr)
        elif args.effect == "bitcrush":
            s = bitcrush(s, args.bits)
        elif args.effect == "compress":
            s = compress(s)
        elif args.effect == "reverse":
            s = list(reversed(s))
        res = write_wav(args.out, s, sr)
        print(json.dumps(res, indent=2) if args.json else f"Applied {args.effect} -> {res['path']}")
        return 0

    if args.cmd == "inspect":
        s, sr = read_wav(args.input)
        data = inspect_samples(s, sr)
        print(json.dumps(data, indent=2))
        return 0

    if args.cmd == "verify":
        data = verify_audio(args.input)
        print(json.dumps(data, indent=2) if args.json else ("PASS" if data["ok"] else f"FAIL: {data['issues']}"))
        return 0 if data["ok"] else 2

    if args.cmd == "waveform":
        data = render_waveform_png(args.input, args.out)
        print(json.dumps(data, indent=2) if args.json else f"Rendered waveform PNG -> {data['path']} ({data['bytes']} bytes)")
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
