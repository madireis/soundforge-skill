"""Zero-dependency stdio JSON-RPC 2.0 MCP server for SoundForge."""
from __future__ import annotations

import json
import shutil
import sys
from typing import Any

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

MCP_TOOLS = [
    {
        "name": "soundforge_doctor",
        "description": "Check Python runtime, zero-dep DSP engine status, and optional FFmpeg availability.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "soundforge_presets",
        "description": "List all 12 built-in procedural UI, game SFX, and atmospheric synthesis presets.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "soundforge_synth",
        "description": "Synthesize a procedural WAV sound effect locally from a preset (e.g. ui-click, game-coin, game-laser, ambient-pad).",
        "inputSchema": {
            "type": "object",
            "required": ["preset", "out_path"],
            "properties": {
                "preset": {"type": "string"},
                "out_path": {"type": "string"},
                "seed": {"type": "integer"},
                "dry_run": {"type": "boolean"},
            },
        },
    },
    {
        "name": "soundforge_master",
        "description": "Master a WAV file locally: trim silence, compress dynamics, fade edges, and normalize to target RMS dBFS & true-peak ceiling.",
        "inputSchema": {
            "type": "object",
            "required": ["in_path", "out_path"],
            "properties": {
                "in_path": {"type": "string"},
                "out_path": {"type": "string"},
                "target_rms_db": {"type": "number"},
                "peak_ceiling_db": {"type": "number"},
            },
        },
    },
    {
        "name": "soundforge_fx",
        "description": "Apply a DSP effect (lowpass, highpass, bitcrush, compress, reverse) to a WAV file.",
        "inputSchema": {
            "type": "object",
            "required": ["in_path", "out_path", "effect"],
            "properties": {
                "in_path": {"type": "string"},
                "out_path": {"type": "string"},
                "effect": {"type": "string", "enum": ["lowpass", "highpass", "bitcrush", "compress", "reverse"]},
                "cutoff_hz": {"type": "number"},
                "bits": {"type": "integer"},
            },
        },
    },
    {
        "name": "soundforge_inspect",
        "description": "Inspect WAV audio metrics (duration, RMS dBFS, true peak, crest factor, DC offset, clipping, silence ratio).",
        "inputSchema": {
            "type": "object",
            "required": ["in_path"],
            "properties": {"in_path": {"type": "string"}},
        },
    },
    {
        "name": "soundforge_verify",
        "description": "Run deterministic QA verification on a WAV file (checks non-silence, zero clipping, safe peak ceiling, DC offset).",
        "inputSchema": {
            "type": "object",
            "required": ["in_path"],
            "properties": {"in_path": {"type": "string"}},
        },
    },
    {
        "name": "soundforge_waveform",
        "description": "Render a zero-dependency PNG peak+RMS waveform image so coding agents can visually inspect generated audio.",
        "inputSchema": {
            "type": "object",
            "required": ["in_path", "out_png"],
            "properties": {
                "in_path": {"type": "string"},
                "out_png": {"type": "string"},
            },
        },
    },
]


def handle_mcp_request(msg: dict[str, Any]) -> dict[str, Any] | None:
    req_id = msg.get("id")
    method = msg.get("method")
    params = msg.get("params") or {}

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "soundforge-skill", "version": __version__},
            },
        }
    if method == "notifications/initialized":
        return None
    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": MCP_TOOLS}}

    if method == "tools/call":
        name = params.get("name")
        args = params.get("arguments") or {}
        try:
            data: Any
            if name == "soundforge_doctor":
                data = {
                    "ok": True,
                    "version": __version__,
                    "python": sys.version.split()[0],
                    "runtimeDependencies": 0,
                    "ffmpegOptional": bool(shutil.which("ffmpeg")),
                    "presetsCount": len(PRESETS),
                }
            elif name == "soundforge_presets":
                data = {"presets": PRESETS}
            elif name == "soundforge_synth":
                if args.get("dry_run"):
                    data = {"dry_run": True, "preset": args["preset"], "out_path": args["out_path"]}
                else:
                    s = synthesize_preset(args["preset"], seed=int(args.get("seed", 42)))
                    data = write_wav(args["out_path"], s)
            elif name == "soundforge_master":
                s, sr = read_wav(args["in_path"])
                s = trim_silence(s)
                s = compress(s)
                s = fade(s, 8.0, 20.0, sr)
                s = normalize(s, float(args.get("target_rms_db", -16.0)), float(args.get("peak_ceiling_db", -1.0)))
                data = write_wav(args["out_path"], s, sr)
            elif name == "soundforge_fx":
                s, sr = read_wav(args["in_path"])
                eff = args["effect"]
                if eff == "lowpass":
                    s = lowpass(s, float(args.get("cutoff_hz", 1200.0)), sr)
                elif eff == "highpass":
                    s = highpass(s, float(args.get("cutoff_hz", 300.0)), sr)
                elif eff == "bitcrush":
                    s = bitcrush(s, int(args.get("bits", 6)))
                elif eff == "compress":
                    s = compress(s)
                elif eff == "reverse":
                    s = list(reversed(s))
                data = write_wav(args["out_path"], s, sr)
            elif name == "soundforge_inspect":
                s, sr = read_wav(args["in_path"])
                data = inspect_samples(s, sr)
            elif name == "soundforge_verify":
                data = verify_audio(args["in_path"])
            elif name == "soundforge_waveform":
                data = render_waveform_png(args["in_path"], args["out_png"])
            else:
                return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Unknown tool: {name}"}}
            return {"jsonrpc": "2.0", "id": req_id, "result": {"content": [{"type": "text", "text": json.dumps(data, indent=2)}]}}
        except Exception as exc:
            return {"jsonrpc": "2.0", "id": req_id, "result": {"isError": True, "content": [{"type": "text", "text": json.dumps({"error": str(exc)})}]}}

    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}


def start_mcp_server() -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            reply = handle_mcp_request(json.loads(line))
            if reply is not None:
                sys.stdout.write(json.dumps(reply) + "\n")
                sys.stdout.flush()
        except Exception as exc:
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(exc)}}) + "\n")
            sys.stdout.flush()
