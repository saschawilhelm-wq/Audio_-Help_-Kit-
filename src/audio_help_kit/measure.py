"""Measure integrated loudness, true peak and loudness range with ffmpeg's ebur128 filter.

ffmpeg reads WAV, MP3, M4A and most other formats, so no extra decoder is needed.
The measurement follows ITU-R BS.1770 / EBU R128, the same method the platforms use.
"""

from __future__ import annotations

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


class FFmpegNotFoundError(RuntimeError):
    """ffmpeg is not installed or not on the PATH."""

    def __init__(self) -> None:
        super().__init__(FFMPEG_INSTALL_HINT_EN)
        self.message_en = FFMPEG_INSTALL_HINT_EN
        self.message_de = FFMPEG_INSTALL_HINT_DE


class MeasurementError(RuntimeError):
    """ffmpeg could not read or measure the file."""


@dataclass(frozen=True)
class Measurement:
    """Loudness figures of one file."""

    integrated_lufs: float
    """Integrated (whole-episode) loudness in LUFS."""
    true_peak_dbtp: float
    """Highest true peak in dBTP (dB relative to full scale, oversampled)."""
    loudness_range_lu: float
    """Loudness range (LRA) in LU: how much the level varies over the episode."""


def find_ffmpeg() -> str:
    """Return the path to ffmpeg, or raise FFmpegNotFoundError with an install hint."""
    path = shutil.which("ffmpeg")
    if path is None:
        raise FFmpegNotFoundError()
    return path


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
        raise MeasurementError(f"ffmpeg could not read {path.name}:\n{tail}")
    measurement = parse_ebur128_summary(result.stderr)
    if math.isinf(measurement.true_peak_dbtp) or measurement.integrated_lufs <= -70.0:
        raise MeasurementError(f"{path.name} seems to be silent, there is nothing to measure.")
    return measurement
