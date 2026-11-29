"""Shared test helpers: synthetic test signals, no real audio needed."""

from __future__ import annotations

import wave
from pathlib import Path

import numpy as np
import pytest

SAMPLE_RATE = 48_000
# 997 Hz instead of 1 kHz so the sine doesn't line up with the sample grid.
SINE_FREQ = 997.0


def write_sine_wav(
    path: Path,
    level_dbfs: float,
    *,
    seconds: float = 10.0,
    channels: int = 2,
    freq: float = SINE_FREQ,
    sample_rate: int = SAMPLE_RATE,
) -> Path:
    """Write a sine with peak level ``level_dbfs`` as 24-bit PCM WAV, same signal in every channel."""
    t = np.arange(int(seconds * sample_rate)) / sample_rate
    amplitude = 10 ** (level_dbfs / 20)
    signal = amplitude * np.sin(2 * np.pi * freq * t)
    frames = np.repeat(signal[:, None], channels, axis=1)
    ints = np.round(frames * (2**23 - 1)).astype("<i4")
    raw = ints.view(np.uint8).reshape(-1, 4)[:, :3].tobytes()  # little-endian 24-bit
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(channels)
        wav.setsampwidth(3)
        wav.setframerate(sample_rate)
        wav.writeframes(raw)
    return path


def expected_sine_lufs(level_dbfs: float, channels: int) -> float:
    """BS.1770 loudness of a ~1 kHz sine: 0 dBFS peak in one channel reads -3.01 LUFS."""
    return level_dbfs - 3.01 + 10 * np.log10(channels)


@pytest.fixture
def sine_wav(tmp_path):
    """Factory fixture: sine_wav(level_dbfs, channels=2, seconds=10) -> Path."""

    def make(level_dbfs: float, channels: int = 2, seconds: float = 10.0, name: str | None = None) -> Path:
        name = name or f"sine_{level_dbfs:+.0f}dBFS_{channels}ch.wav"
        return write_sine_wav(tmp_path / name, level_dbfs, seconds=seconds, channels=channels)

    return make
