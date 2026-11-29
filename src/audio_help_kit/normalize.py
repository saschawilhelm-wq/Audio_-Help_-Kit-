"""Normalize an episode to a platform target. Always writes a new *_normalized file, never touches the original.

How it works:
1. Measure the episode.
2. Apply plain static gain so the integrated loudness hits the target
   (no level riding, the dynamics of the episode stay as they are).
3. Only if that gain would push the loudest moments over the platform's
   true peak limit: run a peak limiter on 4x oversampled audio (which
   approximates true peak), then resample back to the original rate.
4. Measure the written file. If it misses the target or a peak is over the
   limit (limiting lowers loudness a bit, lossy encoders add overshoot),
   correct gain or limiter ceiling and render again, a few times at most.

The output keeps the input's format: WAV stays WAV, MP3 stays MP3 with the
same sample rate, channels and bit rate.
"""

from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from .measure import AudioInfo, Measurement, find_ffmpeg, measure, probe
from .targets import Target

OUTPUT_SUFFIX = "_normalized"
LOUDNESS_TOLERANCE = 0.3
"""Accept the result if integrated loudness is within this many LU of the target."""
LIMITER_MARGIN_DB = 0.3
"""First limiter ceiling sits this far below the true peak limit, for resampling and encoder overshoot."""
MAX_PASSES = 4
OVERSAMPLING = 4
LIMITER_ATTACK_MS = 5
LIMITER_RELEASE_MS = 100

LOSSY_CODECS = {"mp3", "aac", "opus", "vorbis"}
_ENCODERS = {"mp3": "libmp3lame", "aac": "aac", "opus": "libopus", "vorbis": "libvorbis"}
_DEFAULT_BITRATE = 128_000


class NormalizeError(RuntimeError):
    """ffmpeg could not write the normalized file."""


@dataclass(frozen=True)
class NormalizeResult:
    input_path: Path
    output_path: Path
    before: Measurement
    after: Measurement
    gain_db: float
    """Gain applied before the limiter, in dB."""
    limited: bool
    """True if the peak limiter was needed."""
    reached_target: bool
    """True if loudness is within tolerance and peaks are below the limit."""
    lossy_reencode: bool
    """True if the input was MP3/AAC/... and had to be encoded again."""
    replaced_existing: bool = False
    """True if an earlier *_normalized file was replaced (the original is never touched)."""


def output_path_for(path: str | Path) -> Path:
    """episode.mp3 -> episode_normalized.mp3, in the same folder."""
    path = Path(path)
    return path.with_name(f"{path.stem}{OUTPUT_SUFFIX}{path.suffix}")


@cache
def _alimiter_has_latency_option() -> bool:
    """ffmpeg >= 5.1 can compensate the limiter's lookahead delay."""
    result = subprocess.run(
        [find_ffmpeg(), "-hide_banner", "-h", "filter=alimiter"], capture_output=True, text=True
    )
    return "latency" in result.stdout


def _filter_chain(gain_db: float, ceiling_dbtp: float | None, sample_rate: int) -> str:
    chain = [f"volume={gain_db:.3f}dB"]
    if ceiling_dbtp is not None:
        limit = min(1.0, max(0.0625, 10 ** (ceiling_dbtp / 20)))
        limiter = (
            f"alimiter=limit={limit:.6f}:attack={LIMITER_ATTACK_MS}:release={LIMITER_RELEASE_MS}"
            ":level=false"
        )
        if _alimiter_has_latency_option():
            limiter += ":latency=true"
        chain += [f"aresample={sample_rate * OVERSAMPLING}", limiter, f"aresample={sample_rate}"]
    return ",".join(chain)


def _encoder_args(info: AudioInfo) -> list[str]:
    """Encode with the same codec, sample rate, channels and bit rate as the input."""
    args = ["-c:a", _ENCODERS.get(info.codec, info.codec), "-ar", str(info.sample_rate), "-ac", str(info.channels)]
    if info.codec in LOSSY_CODECS:
        args += ["-b:a", str(info.bit_rate or _DEFAULT_BITRATE)]
    elif info.codec == "flac" and info.sample_fmt:
        args += ["-sample_fmt", info.sample_fmt.rstrip("p")]
    return args


def _render(src: Path, dst: Path, info: AudioInfo, gain_db: float, ceiling_dbtp: float | None) -> None:
    cmd = [
        find_ffmpeg(), "-hide_banner", "-nostats", "-nostdin", "-y",
        "-i", str(src),
        "-map", "0:a:0", "-map", "0:v?", "-c:v", "copy",  # keep cover art
        "-map_metadata", "0",                              # keep title, chapters, tags
        "-af", _filter_chain(gain_db, ceiling_dbtp, info.sample_rate),
        *_encoder_args(info),
        str(dst),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    if result.returncode != 0:
        tail = "\n".join(result.stderr.strip().splitlines()[-5:])
        raise NormalizeError(f"ffmpeg could not write {dst.name}:\n{tail}")


def normalize(path: str | Path, target: Target) -> NormalizeResult:
    """Write ``<name>_normalized.<ext>`` next to ``path``, matched to ``target``. ``path`` is only read."""
    src = Path(path).resolve()
    if not src.is_file():
        raise FileNotFoundError(f"File not found: {src}")
    dst = output_path_for(src)
    if dst == src:  # cannot happen with a suffix, but never risk the original
        raise NormalizeError("Output path would overwrite the original.")
    tmp = dst.with_name(f".{dst.stem}.partial{dst.suffix}")
    replaced_existing = dst.exists()

    info = probe(src)
    before = measure(src)
    gain = target.lufs - before.integrated_lufs
    ceiling: float | None = None
    if before.true_peak_dbtp + gain > target.true_peak - LIMITER_MARGIN_DB:
        ceiling = target.true_peak - LIMITER_MARGIN_DB

    try:
        for _ in range(MAX_PASSES):
            used_gain, used_ceiling = gain, ceiling
            _render(src, tmp, info, used_gain, used_ceiling)
            after = measure(tmp)
            loudness_ok = abs(after.integrated_lufs - target.lufs) <= LOUDNESS_TOLERANCE
            peak_ok = after.true_peak_dbtp <= target.true_peak
            if loudness_ok and peak_ok:
                break
            if not peak_ok:
                start = ceiling if ceiling is not None else target.true_peak - LIMITER_MARGIN_DB
                ceiling = start - (after.true_peak_dbtp - target.true_peak) - 0.1
            if not loudness_ok:
                gain += target.lufs - after.integrated_lufs
        os.replace(tmp, dst)
    finally:
        tmp.unlink(missing_ok=True)  # only left over if something failed

    return NormalizeResult(
        input_path=src,
        output_path=dst,
        before=before,
        after=after,
        gain_db=used_gain,
        limited=used_ceiling is not None,
        reached_target=loudness_ok and peak_ok,
        lossy_reencode=info.codec in LOSSY_CODECS,
        replaced_existing=replaced_existing,
    )
