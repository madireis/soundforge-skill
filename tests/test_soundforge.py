import json
import tempfile
import unittest
from pathlib import Path

from soundforge.dsp import (
    PRESETS,
    bitcrush,
    compress,
    lowpass,
    normalize,
    read_wav,
    render_waveform_png,
    synthesize_preset,
    verify_audio,
    write_wav,
)
from soundforge.mcp import MCP_TOOLS, handle_mcp_request


class SoundForgeTests(unittest.TestCase):
    def test_all_12_presets_synthesize_and_verify_cleanly(self):
        self.assertEqual(len(PRESETS), 12)
        with tempfile.TemporaryDirectory() as td:
            for preset in PRESETS:
                wav_path = Path(td) / f"{preset}.wav"
                samples = synthesize_preset(preset)
                info = write_wav(wav_path, samples)
                self.assertGreater(info["bytes"], 1000)
                ver = verify_audio(wav_path)
                self.assertTrue(ver["ok"], f"{preset} failed verify: {ver['issues']}")
                self.assertEqual(ver["stats"]["clipped_samples"], 0)

    def test_dsp_effects_and_waveform_png(self):
        with tempfile.TemporaryDirectory() as td:
            wav_in = Path(td) / "coin.wav"
            wav_fx = Path(td) / "coin_crushed.wav"
            png_out = Path(td) / "wave.png"

            samples = synthesize_preset("game-coin")
            write_wav(wav_in, samples)
            loaded, sr = read_wav(wav_in)
            processed = normalize(compress(lowpass(bitcrush(loaded, 5, 3), 2800, sr)))
            write_wav(wav_fx, processed, sr)
            self.assertTrue(verify_audio(wav_fx)["ok"])

            img = render_waveform_png(wav_fx, png_out)
            self.assertTrue(img["ok"])
            self.assertEqual(png_out.read_bytes()[:8], b"\x89PNG\r\n\x1a\n")

    def test_verify_catches_silent_and_clipped_audio(self):
        with tempfile.TemporaryDirectory() as td:
            silent = Path(td) / "silent.wav"
            write_wav(silent, [0.0] * 4410)
            self.assertFalse(verify_audio(silent)["ok"])

            clipped = Path(td) / "clipped.wav"
            write_wav(clipped, [1.0] * 4410)
            res = verify_audio(clipped)
            self.assertFalse(res["ok"])
            self.assertGreater(res["stats"]["clipped_samples"], 0)

    def test_mcp_protocol_tools(self):
        init = handle_mcp_request({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
        self.assertEqual(init["result"]["serverInfo"]["name"], "soundforge-skill")
        listed = handle_mcp_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        self.assertEqual(len(listed["result"]["tools"]), len(MCP_TOOLS))
        doc = handle_mcp_request({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "soundforge_doctor", "arguments": {}}})
        parsed = json.loads(doc["result"]["content"][0]["text"])
        self.assertEqual(parsed["runtimeDependencies"], 0)


if __name__ == "__main__":
    unittest.main()
