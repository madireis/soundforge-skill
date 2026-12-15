import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import {
  generateKpiHero,
  generateBeforeAfter,
  generateLogoLockup,
  generateTermDemo,
  generateSocialCard,
} from "../../launchcraft/src/index.mjs";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const outDir = path.join(root, "assets");
const bench = JSON.parse(fs.readFileSync(path.join(root, "benchmarks/results.json"), "utf8"));

generateLogoLockup(
  { name: "SoundForge", badge: "DSP SKILL", accent: "#a78bfa", accentSecondary: "#38bdf8" },
  { outDir, prefix: "logo" }
);

generateKpiHero(
  {
    name: "soundforge-skill",
    repo: "madireis/soundforge-skill",
    headlinePrimary: "Give your coding agent",
    headlineSecondary: "a local sound studio.",
    subtitle: "Procedural UI clicks, game SFX, mastering & zero-dep PNG waveform self-checks. Pure Python stdlib.",
    compatibility: "Works with Claude Code, Codex, Cursor, Gemini CLI, OpenCode, Antigravity & MCP",
    accent: "#a78bfa",
    metrics: [
      { label: "Runtime pip deps", value: "0 deps", note: "Pure Python stdlib (math, wave, struct, zlib). No FFmpeg required." },
      { label: "Synth + QA 12 SFX", value: `${bench.synthAndVerifyAll12Ms} ms`, note: `${bench.presetsVerifiedZeroClip}/${bench.presetsCount} presets verified 0 clipped samples.` },
      { label: "Waveform PNG check", value: `${bench.waveformPngRenderMs} ms`, note: `${bench.waveformPngKb} KB peak+RMS PNG encoded natively with zlib.` },
    ],
  },
  { outDir, prefix: "hero", scale: 2 }
);

generateBeforeAfter(
  {
    title: "Adding Audio to Indie Apps & Games: Paid APIs vs. SoundForge",
    subtitle: "Deterministic local synthesis + visual waveform verification in milliseconds.",
    before: {
      badge: "WITHOUT SOUNDFORGE",
      headline: "Silent apps or paid SFX subscriptions",
      metric: "$29/mo + blind",
      points: [
        "Scraping stock sound packs with mismatched loudness & license traps",
        "Cloud audio APIs require API keys, billing, and slow network round-trips",
        "Agents generate clipped or completely silent WAV files with no QA check",
        "Heavy native dependencies (FFmpeg, Pillow, numpy, librosa) break installs",
      ],
    },
    after: {
      badge: "WITH SOUNDFORGE",
      headline: "Zero-dep local DSP + self-check",
      metric: `${bench.synthAndVerifyAll12Ms} ms`,
      points: [
        "12 procedural UI/game SFX presets synthesized locally with real DSP math",
        "0 external packages — pure Python stdlib runs anywhere immediately",
        "Deterministic verify checks RMS, True Peak, DC offset & clipped samples",
        "Built-in zlib PNG waveform visualizer lets agents inspect their own audio",
      ],
    },
  },
  { outDir, prefix: "before-after", scale: 2 }
);

generateTermDemo(
  {
    title: "soundforge — zero-dep local DSP & audio QA for coding agents",
    width: 860,
    lines: [
      { type: "cmd", text: "python -m soundforge synth game-powerup --out sfx/powerup.wav --json", delay: 0.2 },
      { type: "ok", text: "✓ Synthesized sfx/powerup.wav (0.56s, 44.1kHz, 49.4 KB)", delay: 1.0 },
      { type: "cmd", text: "python -m soundforge fx bitcrush sfx/powerup.wav --bits 6 --out sfx/retro.wav", delay: 2.0 },
      { type: "accent", text: "✓ Applied 6-bit retro crush -> sfx/retro.wav", delay: 2.7 },
      { type: "cmd", text: "python -m soundforge verify sfx/retro.wav --json", delay: 3.6 },
      { type: "ok", text: "✓ ok: true · RMS -14.0 dBFS · True Peak -1.0 dBFS · clipped_samples: 0", delay: 4.3 },
      { type: "cmd", text: "python -m soundforge waveform sfx/retro.wav --out sfx/retro.png", delay: 5.2 },
      { type: "ok", text: `✓ Rendered 900x280 peak+RMS waveform PNG in ${bench.waveformPngRenderMs}ms (0 external libs)`, delay: 5.9 },
    ],
  },
  { outPath: path.join(outDir, "terminal-demo.svg") }
);

generateSocialCard(
  {
    name: "soundforge-skill",
    repo: "madireis/soundforge-skill",
    tagline: "Zero-Dependency Local DSP Sound Studio & MCP Server for Coding Agents",
    install: "python -m soundforge synth ui-click --out click.wav",
    accent: "#a78bfa",
    stats: ["0 Python Deps", "12 Procedural SFX", "Zlib PNG Waveforms", "8 MCP Tools"],
  },
  { outPath: path.join(outDir, "social-preview.png"), scale: 1 }
);

// Build interactive audio-playback showcase site/index.html
const sampleFiles = ["ui-click", "ui-success", "game-coin", "game-laser", "game-powerup", "ambient-pad"];
const siteHtml = `<!doctype html>
<html lang="en" class="dark">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>SoundForge — Zero-Dep Local DSP Sound Studio for Coding Agents</title>
  <style>
    :root { --bg:#090d16; --surface:#111827; --border:rgba(148,163,184,0.16); --text:#f8fafc; --muted:#94a3b8; --accent:#a78bfa; --cyan:#38bdf8; }
    * { box-sizing:border-box; margin:0; padding:0; }
    body { background:var(--bg); color:var(--text); font-family:Inter,system-ui,sans-serif; line-height:1.6; }
    .wrap { max-width:1040px; margin:0 auto; padding:0 24px 64px; }
    header { display:flex; justify-content:space-between; align-items:center; padding:22px 0; border-bottom:1px solid var(--border); }
    header img { height:40px; }
    .btn { background:var(--accent); color:#1e1b4b; font-weight:700; padding:10px 18px; border-radius:10px; text-decoration:none; font-size:14px; }
    .hero { text-align:center; padding:56px 0 32px; }
    h1 { font-size:clamp(34px,5.2vw,56px); font-weight:800; letter-spacing:-0.04em; line-height:1.08; }
    .hero p { color:var(--muted); max-width:660px; margin:16px auto 28px; font-size:18px; }
    .grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(280px,1fr)); gap:16px; margin:28px 0; }
    .card { background:var(--surface); border:1px solid var(--border); border-radius:14px; padding:18px; }
    .card h3 { font-family:monospace; color:var(--cyan); margin-bottom:10px; font-size:15px; }
    audio { width:100%; height:36px; }
    .frame { margin:28px 0; border-radius:16px; overflow:hidden; border:1px solid var(--border); }
    .frame img { width:100%; display:block; }
  </style>
</head>
<body>
  <div class="wrap">
    <header>
      <img src="../assets/logo-dark.svg" alt="SoundForge" />
      <a class="btn" href="https://github.com/madireis/soundforge-skill">Star on GitHub</a>
    </header>
    <section class="hero">
      <h1>Give your coding agent<br />a zero-dep local sound studio.</h1>
      <p>Synthesize tactile UI clicks &amp; game SFX, master WAV audio, and verify waveforms locally in pure Python stdlib.</p>
      <div class="frame"><img src="../assets/hero-dark.png" alt="SoundForge Hero" /></div>
    </section>
    <h2>Listen to Pure-Python Synthesized Samples</h2>
    <div class="grid">
      ${sampleFiles.map((s) => `<div class="card"><h3>${s}.wav</h3><audio controls src="../samples/${s}.wav"></audio></div>`).join("")}
    </div>
    <div class="frame"><img src="../assets/waveform-sample.png" alt="Pure-Python zlib rendered waveform PNG" /></div>
  </div>
</body>
</html>`;
fs.mkdirSync(path.join(root, "site"), { recursive: true });
fs.writeFileSync(path.join(root, "site/index.html"), siteHtml, "utf8");
console.log("Generated visuals & interactive audio site for soundforge-skill.");
