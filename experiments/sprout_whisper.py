"""Opt-in local push-to-talk transcription adapter for SPROUT.

No downloads, network calls, microphone access, or model execution at import.
Run --test for adapter contract tests; these mock whisper-cli, not speech quality.
"""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import wave


def transcribe(audio, binary, model, *, language="en", timeout=120):
    audio, binary, model = (Path(p).expanduser().resolve(strict=True) for p in (audio, binary, model))
    if not all(p.is_file() for p in (audio, binary, model)):
        raise ValueError("Audio, executable and model must be files")
    if language not in ("en", "es", "auto"):
        raise ValueError("Unsupported language")
    with wave.open(str(audio), "rb") as wav:
        if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) != (1, 2, 16000):
            raise ValueError("Expected mono 16-bit 16 kHz WAV")
        if not 0 < wav.getnframes() <= 30 * 16000:
            raise ValueError("Expected a recording of at most 30 seconds")
    with tempfile.TemporaryDirectory(prefix="sprout-voice-") as directory:
        output = Path(directory) / "transcript"
        command = [str(binary), "-m", str(model), "-f", str(audio), "-l", language,
                   "-t", "2", "-ng", "--output-txt", "-of", str(output)]
        # Only fixed arguments and operator-configured local paths; no shell or inherited API secrets.
        subprocess.run(command, check=True, timeout=timeout, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, env={"PATH": os.defpath, "HOME": directory})
        return output.with_suffix(".txt").read_text(encoding="utf-8").strip()


class AdapterTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.audio, self.binary, self.model = root/"audio.wav", root/"whisper-cli", root/"model.bin"
        self.binary.touch()
        self.model.touch()
        self.make_wav(16000)

    def make_wav(self, rate):
        with wave.open(str(self.audio), "wb") as wav:
            wav.setparams((1, 2, rate, 0, "NONE", "not compressed"))
            wav.writeframes(b"\x00\x00" * 160)

    @patch("subprocess.run")
    def test_transcript_and_safe_invocation(self, run):
        def fake(args, **kwargs):
            self.assertIn("-ng", args)
            self.assertNotIn("OPENAI_API_KEY", kwargs["env"])
            self.assertNotIn("shell", kwargs)
            Path(args[args.index("-of")+1]+".txt").write_text("Hello Sprout", encoding="utf-8")
        run.side_effect = fake
        self.assertEqual(transcribe(self.audio, self.binary, self.model), "Hello Sprout")
        self.assertFalse(Path(run.call_args.args[0][-1]+".txt").exists())

    @patch("subprocess.run")
    def test_invalid_audio(self, run):
        self.make_wav(8000)
        with self.assertRaises(ValueError):
            transcribe(self.audio, self.binary, self.model)
        run.assert_not_called()

    @patch("subprocess.run", side_effect=subprocess.TimeoutExpired("whisper", 1))
    def test_timeout_fails_closed(self, run):
        with self.assertRaises(subprocess.TimeoutExpired):
            transcribe(self.audio, self.binary, self.model, timeout=1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("--binary")
    parser.add_argument("--model")
    parser.add_argument("--audio")
    parser.add_argument("--language", default="en", choices=("en", "es", "auto"))
    args = parser.parse_args()
    if args.test:
        unittest.main(argv=["sprout_whisper", "-v"])
    elif all((args.binary, args.model, args.audio)):
        print(transcribe(args.audio, args.binary, args.model, language=args.language))
    else:
        parser.error("Provide --binary, --model and --audio, or --test")
