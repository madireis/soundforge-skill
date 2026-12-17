<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../../assets/logo-dark.svg" />
  <img src="../../assets/logo-light.svg" alt="SoundForge" width="320" />
</picture>

<h3>为 AI 编程助手打造的零依赖本地音频合成、母带处理与波形自检工作室</h3>

<p>
  纯 Python 标准库（0 外部依赖，无需 FFmpeg/Pillow），内置 12 套 UI/游戏程序化音效合成、响度母带处理、削波校验、原生 PNG 波形图渲染与 8 个 MCP 工具。
</p>

<p>
  <a href="../../README.md">English</a> · <strong>简体中文</strong> · <a href="README.ja.md">日本語</a>
</p>

</div>
[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-madireis-soundforge-skill-266b8271/badge.svg)](https://www.tensorblock.co/mcp/servers/github-madireis-soundforge-skill-266b8271)


```bash
python -m soundforge synth ui-click --out click.wav --json
python -m soundforge verify click.wav --json
python -m soundforge waveform click.wav --out click.png
npx skills add madireis/soundforge-skill
```

详情请参见 [README.md](../../README.md)。
