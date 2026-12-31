"""Shared test helpers: synthetic test signals, no real audio needed."""

from __future__ import annotations

import wave
from pathlib import Path

import numpy as np
import pytest

SAMPLE_RATE = 48_000
# 997 Hz instead of 1 kHz so the sine doesn't line up with the sample grid.
SINE_FREQ = 997.0


def write_wav(path: Path, signal: np.ndarray, *, channels: int = 2, sample_rate: int = SAMPLE_RATE) -> Path:
    """Write a mono float signal (-1..1) as 24-bit PCM WAV, same signal in every channel."""
    frames = np.repeat(np.asarray(signal)[:, None], channels, axis=1)
    ints = np.round(np.clip(frames, -1, 1) * (2**23 - 1)).astype("<i4")
    raw = ints.view(np.uint8).reshape(-1, 4)[:, :3].tobytes()  # little-endian 24-bit
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(channels)
        wav.setsampwidth(3)
        wav.setframerate(sample_rate)
        wav.writeframes(raw)
    return path


def sine(level_dbfs: float, seconds: float, freq: float = SINE_FREQ, sample_rate: int = SAMPLE_RATE) -> np.ndarray:
    t = np.arange(int(seconds * sample_rate)) / sample_rate
    return 10 ** (level_dbfs / 20) * np.sin(2 * np.pi * freq * t)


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
    return write_wav(path, sine(level_dbfs, seconds, freq, sample_rate), channels=channels, sample_rate=sample_rate)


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


@pytest.fixture
def burst_wav(tmp_path):
    """Quiet sine with short loud bursts: low loudness, high peaks, so normalizing needs the limiter.

    burst_wav(base_dbfs=-30, burst_dbfs=-2) -> Path
    """

    def make(base_dbfs: float = -30.0, burst_dbfs: float = -2.0, seconds: float = 10.0, channels: int = 2) -> Path:
        signal = sine(base_dbfs, seconds)
        loud = sine(burst_dbfs, seconds)
        burst = np.zeros_like(signal, dtype=bool)
        for start in range(0, len(signal), SAMPLE_RATE):  # 2 ms burst every second
            burst[start : start + SAMPLE_RATE // 500] = True
        signal[burst] = loud[burst]
        return write_wav(tmp_path / "bursts.wav", signal, channels=channels)

    return make


def speech_like(seconds: float = 40.0, level_db: float = -20.0, noise_db: float = -80.0, seed: int = 1) -> np.ndarray:
    """Noise shaped like talking: syllables with short gaps, a longer pause every few seconds.

    ``level_db`` is the RMS level while "talking", ``noise_db`` the RMS level of the constant background.
    """
    rng = np.random.default_rng(seed)
    count = int(seconds * SAMPLE_RATE)
    t = np.arange(count) / SAMPLE_RATE
    voice = np.sin(2 * np.pi * 180 * t) + 0.6 * np.sin(2 * np.pi * 550 * t) + 0.3 * np.sin(2 * np.pi * 1700 * t)
    voice *= 10 ** (level_db / 20) / np.sqrt(np.mean(voice**2))
    syllables = np.clip(3 * np.sin(2 * np.pi * 3 * t) + 1.5, 0, 1)  # swells in and out three times a second
    talking = np.clip(20 * (3.0 - t % 3.6), 0, 1)  # 3 s of talking, 0.6 s of pause
    return voice * syllables * talking + rng.standard_normal(count) * 10 ** (noise_db / 20)
