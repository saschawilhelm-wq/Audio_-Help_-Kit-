"""Measure integrated loudness, true peak and loudness range with ffmpeg's ebur128 filter.

ffmpeg reads WAV, MP3, M4A and most other formats, so no extra decoder is needed.
The measurement follows ITU-R BS.1770 / EBU R128, the same method the platforms use.
"""

from __future__ import annotations

import json
import math
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

FFMPEG_INSTALL_HINT_EN = (
    "Audio Help Kit needs the free program ffmpeg, and it was not found on this computer.\n"
    "Install it, then open a new terminal and try again:\n"
    "  macOS:    brew install ffmpeg            (needs Homebrew, https://brew.sh)\n"
    "  Windows:  winget install ffmpeg\n"
    "  Linux:    sudo apt install ffmpeg        (Debian/Ubuntu)\n"
    "More options: https://ffmpeg.org/download.html"
)

FFMPEG_INSTALL_HINT_DE = (
    "Audio Help Kit braucht das kostenlose Programm ffmpeg, und es wurde auf diesem Computer nicht gefunden.\n"
    "Installiere es, öffne dann ein neues Terminal und versuche es noch einmal:\n"
    "  macOS:    brew install ffmpeg            (braucht Homebrew, https://brew.sh)\n"
    "  Windows:  winget install ffmpeg\n"
    "  Linux:    sudo apt install ffmpeg        (Debian/Ubuntu)\n"
    "Weitere Möglichkeiten: https://ffmpeg.org/download.html"
)

LOSSY_CODECS = {"mp3", "aac", "opus", "vorbis"}


class FFmpegNotFoundError(RuntimeError):
    """ffmpeg is not installed or not on the PATH."""

    def __init__(self) -> None:
        super().__init__(FFMPEG_INSTALL_HINT_EN)
        self.message_en = FFMPEG_INSTALL_HINT_EN
        self.message_de = FFMPEG_INSTALL_HINT_DE


class MeasurementError(RuntimeError):
    """ffmpeg could not read or measure the file."""

    def __init__(self, message_en: str, message_de: str | None = None) -> None:
        super().__init__(message_en)
        self.message_en = message_en
        self.message_de = message_de or message_en


@dataclass(frozen=True)
class Measurement:
    """Loudness figures of one file."""

    integrated_lufs: float
    """Integrated (whole-episode) loudness in LUFS."""
    true_peak_dbtp: float
    """Highest true peak in dBTP (dB relative to full scale, oversampled)."""
    loudness_range_lu: float
    """Loudness range (LRA) in LU: how much the level varies over the episode."""
    channels: int | None = None
    """Number of audio channels (1 = mono), if known."""


@dataclass(frozen=True)
class AudioInfo:
    """Format details of the first audio stream, as reported by ffprobe."""

    codec: str
    sample_rate: int
    channels: int
    bit_rate: int | None
    sample_fmt: str | None


def find_ffmpeg(program: str = "ffmpeg") -> str:
    """Return the path to ffmpeg (or ffprobe, which ships with it), or raise FFmpegNotFoundError."""
    path = shutil.which(program)
    if path is None:
        raise FFmpegNotFoundError()
    return path


def probe(path: str | Path) -> AudioInfo:
    """Codec, sample rate, channels and bit rate of the first audio stream."""
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"File not found: {path}")
    cmd = [
        find_ffmpeg("ffprobe"), "-v", "error", "-select_streams", "a:0",
        "-show_entries", "stream=codec_name,sample_rate,channels,bit_rate,sample_fmt:format=bit_rate",
        "-of", "json", str(path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    try:
        data = json.loads(result.stdout or "{}")
        stream = data["streams"][0]
    except (json.JSONDecodeError, KeyError, IndexError):
        raise MeasurementError(
            f"No audio found in {path.name}.", f"In {path.name} wurde keine Tonspur gefunden."
        ) from None
    bit_rate = stream.get("bit_rate") or data.get("format", {}).get("bit_rate")
    return AudioInfo(
        codec=stream["codec_name"],
        sample_rate=int(stream["sample_rate"]),
        channels=int(stream["channels"]),
        bit_rate=int(bit_rate) if bit_rate and str(bit_rate).isdigit() else None,
        sample_fmt=stream.get("sample_fmt"),
    )


_SUMMARY_PATTERNS = {
    "integrated_lufs": re.compile(r"Integrated loudness:\s*I:\s*(-?inf|-?\d+(?:\.\d+)?)\s*LUFS", re.S),
    "loudness_range_lu": re.compile(r"Loudness range:\s*LRA:\s*(-?inf|-?\d+(?:\.\d+)?)\s*LU", re.S),
    "true_peak_dbtp": re.compile(r"True peak:\s*Peak:\s*(-?inf|-?\d+(?:\.\d+)?)\s*dBFS", re.S),
}


def parse_ebur128_summary(output: str) -> Measurement:
    """Parse the summary block that ffmpeg's ebur128 filter prints at the end of its log."""
    idx = output.rfind("Summary:")
    if idx == -1:
        raise MeasurementError("ffmpeg did not print a loudness summary.")
    summary = output[idx:]
    values: dict[str, float] = {}
    for key, pattern in _SUMMARY_PATTERNS.items():
        match = pattern.search(summary)
        if match is None:
            raise MeasurementError(f"Could not find {key} in ffmpeg's loudness summary.")
        values[key] = float(match.group(1))  # float() understands "-inf"
    return Measurement(**values)


_CHANNEL_LAYOUTS = {"mono": 1, "stereo": 2}


def _parse_channels(output: str) -> int | None:
    """Channel count from ffmpeg's input stream line, e.g. 'Audio: mp3, 44100 Hz, mono, fltp'."""
    match = re.search(r"Stream #0:\d+.*?: Audio: [^\n]*?, \d+ Hz, ([^,\n]+)", output)
    if match is None:
        return None
    layout = match.group(1).strip()
    if layout in _CHANNEL_LAYOUTS:
        return _CHANNEL_LAYOUTS[layout]
    count = re.match(r"(\d+) channels", layout)
    if count:
        return int(count.group(1))
    return 2 if "(" in layout or "." in layout else None  # e.g. "5.1(side)": not mono


def measure(path: str | Path, *, dual_mono: bool = False) -> Measurement:
    """Measure the first audio stream of ``path``.

    ``dual_mono``: treat a mono file as if it were played on two speakers
    (ffmpeg's ``dualmono`` option, +3 LU for mono files, no effect on stereo).
    Off by default, which is plain ITU-R BS.1770.
    """
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"File not found: {path}")
    ffmpeg = find_ffmpeg()

    options = "peak=true:framelog=quiet"
    if dual_mono:
        options += ":dualmono=true"
    cmd = [
        ffmpeg, "-hide_banner", "-nostats", "-nostdin",
        "-i", str(path),
        "-map", "0:a:0",
        "-af", f"ebur128={options}",
        "-f", "null", "-",
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    if result.returncode != 0:
        tail = "\n".join(result.stderr.strip().splitlines()[-5:])
        raise MeasurementError(
            f"{path.name} could not be read. Is it an audio file?\n{tail}",
            f"{path.name} konnte nicht gelesen werden. Ist es eine Audiodatei?\n{tail}",
        )
    measurement = parse_ebur128_summary(result.stderr)
    channels = _parse_channels(result.stderr)
    if channels is not None:
        measurement = Measurement(
            measurement.integrated_lufs, measurement.true_peak_dbtp,
            measurement.loudness_range_lu, channels,
        )
    if math.isinf(measurement.true_peak_dbtp) or measurement.integrated_lufs <= -70.0:
        raise MeasurementError(
            f"{path.name} seems to be silent, there is nothing to measure.",
            f"{path.name} scheint stumm zu sein, da gibt es nichts zu messen.",
        )
    return measurement
