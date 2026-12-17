<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.svg" />
  <img src="assets/logo-light.svg" alt="SoundForge" width="320" />
</picture>

<h3>Give your coding agent a zero-dependency local sound studio.</h3>

<p>
  Synthesize tactile UI clicks &amp; game SFX, master WAV audio, verify true peaks &amp; silence, and render waveform PNGs for visual agent self-checks.<br />
  <strong>Pure Python stdlib · 0 external dependencies · No FFmpeg required · No cloud · No API keys · Zero telemetry</strong>
</p>

<p>
  <strong>English</strong> ·
  <a href="docs/readme/README.zh-CN.md">简体中文</a> ·
  <a href="docs/readme/README.ja.md">日本語</a>
</p>

<p>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-a78bfa?style=flat-square" alt="License: MIT" /></a>
  <img src="https://img.shields.io/badge/python%20deps-0%20(stdlib)-10b981?style=flat-square" alt="Zero Python dependencies" />
  <img src="https://img.shields.io/badge/presets-12%20DSP%20SFX-a78bfa?style=flat-square" alt="12 SFX presets" />
  <img src="https://img.shields.io/badge/MCP%20tools-8-38bdf8?style=flat-square" alt="8 MCP tools" />
  <img src="https://img.shields.io/badge/works%20with-Claude%20Code%20%7C%20Codex%20%7C%20Cursor%20%7C%20Gemini%20CLI-111827?style=flat-square" alt="Works with coding agents" />
</p>

<p>
  <a href="#quick-start"><strong>Quick Start</strong></a> ·
  <a href="#procedural-sfx-presets"><strong>12 Presets</strong></a> ·
  <a href="#visual-self-check-waveform"><strong>Waveform Verifier</strong></a> ·
  <a href="#before--after"><strong>Before / After</strong></a> ·
  <a href="#mcp-server--agent-skills"><strong>MCP &amp; Skills</strong></a> ·
  <a href="https://madireis.github.io/soundforge-skill/"><strong>Audio Showcase</strong></a>
</p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/hero-dark.png" />
  <img src="assets/hero-light.png" alt="SoundForge — 0 Python deps, 12 verified DSP presets, native zlib waveform PNGs" width="920" />
</picture>

</div>
[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-madireis-soundforge-skill-266b8271/badge.svg)](https://www.tensorblock.co/mcp/servers/github-madireis-soundforge-skill-266b8271)


---

## Why SoundForge Exists

Coding agents building indie apps, web UIs, and games either ship completely silent experiences or force you to hunt for mismatched stock sound packs and paid cloud audio APIs. Even worse, when an LLM generates raw WAV bytes blind, it has no way to check if the output clipped, drifted off DC zero, or ended up silent.

**SoundForge** equips Claude Code, Codex, Cursor, Gemini CLI, OpenCode, and Antigravity with a complete **pure-Python standard library DSP engine (`dependencies = []`)**:
* **12 procedural UI, game, and ambient SFX presets** built from real oscillators, ADSR envelopes, exponential sweeps, and filters.
* **Mastering & DSP effects** (`normalize`, `trim_silence`, `compress`, `fade`, `lowpass`, `highpass`, `bitcrush`, `reverse`).
* **Deterministic QA & visual self-check** — `verify` checks RMS dBFS, True Peak ceiling, DC offset, and clipped samples, while `waveform` encodes a **peak + RMS PNG directly with Python `zlib`** (no Pillow, no matplotlib, no FFmpeg!) so multimodal coding agents can literally inspect the audio they generated.

---

## Quick Start

```bash
# Install locally (0 external dependencies!)
pip install git+https://github.com/madireis/soundforge-skill.git

# Check environment & list presets
python -m soundforge doctor --json
python -m soundforge presets

# Synthesize a crisp button click or arcade coin pickup
python -m soundforge synth ui-click --out sfx/click.wav --json
python -m soundforge synth game-powerup --out sfx/powerup.wav --json

# Apply 6-bit retro crunch, verify zero clipping, and render a waveform PNG
python -m soundforge fx bitcrush sfx/powerup.wav --bits 6 --out sfx/retro.wav
python -m soundforge verify sfx/retro.wav --json
python -m soundforge waveform sfx/retro.wav --out sfx/retro.png
```

### Install as an Agent Skill / Plugin or MCP Server

```bash
# Universal Agent Skills (Claude Code, Codex, Cursor, Gemini CLI, OpenCode, Antigravity)
npx skills add madireis/soundforge-skill

# Claude Code plugin marketplace
/plugin marketplace add madireis/soundforge-skill
/plugin install soundforge-skill@soundforge-skill

# Register stdio MCP server
claude mcp add soundforge -- python -m soundforge mcp
codex mcp add soundforge -- python -m soundforge mcp
```

<p align="center">
  <img src="assets/terminal-demo.svg" alt="SoundForge terminal workflow" width="860" />
</p>

---

## Visual Self-Check Waveform

Generated natively with Python's built-in `zlib` encoder (`python -m soundforge waveform samples/game-powerup.wav --out assets/waveform-sample.png`) — cyan shows true peak envelope, emerald shows RMS energy, and red flags any clipped sample (`>= 0 dBFS`):

<p align="center">
  <img src="assets/waveform-sample.png" alt="SoundForge pure-Python rendered peak and RMS waveform PNG" width="860" />
</p>

---

## Before / After

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/before-after-dark.png" />
    <img src="assets/before-after-light.png" alt="Paid SFX APIs vs SoundForge zero-dep local DSP" width="880" />
  </picture>
</p>

---

## Procedural SFX Presets

| Preset | Category | Synthesis Profile |
| :--- | :---: | :--- |
| `ui-click` | UI | High-passed fast exponential pitch drop + micro noise burst (55 ms) |
| `ui-pop` | UI | Smooth upward pitch-swept sine bubble (95 ms) |
| `ui-hover` | UI | Ultra-subtle attenuated focus tick (35 ms) |
| `ui-success` | UI | Major triad harmonic chime (`C5 → E5 → G5`, 440 ms) |
| `ui-error` | UI | Low-passed descending minor-second alert (320 ms) |
| `ui-toggle` | UI | Dual-impulse mechanical switch snap (70 ms) |
| `game-coin` | Game | Arcade `B5 → E6` harmonic pickup arpeggio (340 ms) |
| `game-laser` | Game | Exponential saw/sine sci-fi frequency sweep (220 ms) |
| `game-jump` | Game | Elastic upward square/sine pitch slide (210 ms) |
| `game-hit` | Game | Sub-bass impact drop + filtered noise crack (190 ms) |
| `game-powerup` | Game | 4-note ascending heroic fanfare (`A4 → C#5 → E5 → A5`, 560 ms) |
| `ambient-pad` | Atmosphere | Warm detuned fifths lush synth swell (1.6 s) |

---

## MCP Server & Agent Skills

Expose all 8 tools (`soundforge_doctor`, `soundforge_presets`, `soundforge_synth`, `soundforge_master`, `soundforge_fx`, `soundforge_inspect`, `soundforge_verify`, `soundforge_waveform`) over stdio JSON-RPC 2.0:

```json
{
  "mcpServers": {
    "soundforge": {
      "command": "python",
      "args": ["-m", "soundforge", "mcp"]
    }
  }
}
```

## Benchmarks

Reproducible locally with `python benchmarks/run_bench.py` ([`benchmarks/results.json`](benchmarks/results.json)):

* **0 external Python dependencies** (pure stdlib)
* **12/12 presets verified** with `0` clipped samples and safe `-1.0 dBFS` peak ceilings
* **Native `900×280` waveform PNG** encoded with `zlib` in milliseconds

## Try on Glama

You can inspect [SoundForge on Glama](https://glama.ai/mcp/servers/@madireis/soundforge-skill) before installing locally to:

- browse the server's tools and check its quality score
- test the server online using [MCP Inspector](https://glama.ai/mcp/inspector)

<a href="https://glama.ai/mcp/servers/@madireis/soundforge-skill">
  <img width="380" height="200" src="https://glama.ai/mcp/servers/@madireis/soundforge-skill/badge" alt="SoundForge MCP server" />
</a>

## License

[MIT](LICENSE)
