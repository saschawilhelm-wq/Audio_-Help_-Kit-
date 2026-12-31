"""Look at the recording itself: background noise, clipping, gaps, dropouts, level jumps.

The file is decoded once by ffmpeg and read block by block, so long episodes
don't fill the memory. This module only delivers numbers and times; the
wording for podcasters is in quality.py.
"""

from __future__ import annotations

import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .measure import LOSSY_CODECS, MeasurementError, find_ffmpeg, probe

FRAME_S = 0.005
"""Smallest time step, for dropouts."""
FRAMES_PER_WINDOW = 10
"""Levels are taken over 50 ms: short enough to catch the pauses between words."""
BLOCK_FRAMES = 2000
FLOOR_DB = -120.0

CLIP_LEVEL = 32766 / 32768
CLIP_RUN = 3
"""Three samples in a row at full scale: a clean waveform only touches the maximum."""
CLIP_MERGE_S = 1.0

NOISE_PERCENTILE = 5
NOISE_HIGHPASS_HZ = 80
"""Rumble below the voice is barely audible and would make the noise look worse than it sounds."""
DIGITAL_SILENCE_DB = -80.0

SILENCE_MIN_S = 5.0
DROPOUT_PEAK = 2 / 32768
DROPOUT_MIN_FRAMES = 2
DROPOUT_MAX_S = 0.5
DROPOUT_EDGE_DB = 15.0
"""A dropout cuts into the voice: the signal right before and after is within this many dB of the
speech level. Edited or gated pauses fade into silence and don't count."""
DROPOUT_JUMP = 0.15
"""... and the waveform is cut off mid-swing: the last sample before the gap, or the first one after it,
is at least this share of the peak next to it. Computer voices have silent gaps too, but swing out first."""

PASSAGE_PAUSE_S = 0.3
PASSAGE_MIN_S = 1.0
PASSAGE_MAX_S = 5.0
PASSAGE_MIN_COUNT = 8


@dataclass(frozen=True)
class Span:
    """A stretch of time in seconds."""

    start: float
    length: float


@dataclass(frozen=True)
class Analysis:
    duration: float
    speech_db: float
    """Typical level while someone is talking, in dBFS (RMS)."""
    noise_db: float
    """Level of the quietest moments, in dBFS (RMS)."""
    clipping: tuple[float, ...] = ()
    """Times of clipped places; everything within one second counts as one place."""
    silences: tuple[Span, ...] = ()
    dropouts: tuple[float, ...] = ()
    level_spread: float | None = None
    """dB between the quiet and the loud passages, None if there is too little speech to tell."""
    quiet_passages: tuple[Span, ...] = ()
    lossy: bool = False
    """MP3, AAC, ...: encoding blurs the traces of clipping and dropouts, so most of them can't be found."""

    @property
    def noise_distance(self) -> float:
        """How far the background is below the voice, in dB."""
        return self.speech_db - self.noise_db


def _db(power: np.ndarray | float) -> np.ndarray:
    return 10 * np.log10(np.maximum(power, 10 ** (FLOOR_DB / 10)))


def _runs(mask: np.ndarray) -> np.ndarray:
    """Start and end (exclusive) index of every run of True values, one row per run."""
    edges = np.diff(np.concatenate(([0], mask.astype(np.int8), [0])))
    return np.column_stack((np.flatnonzero(edges == 1), np.flatnonzero(edges == -1)))


def _merge_times(times: np.ndarray, gap: float) -> tuple[float, ...]:
    """One entry per ``gap`` seconds, so constant faults still count as many places."""
    merged: list[float] = []
    for t in np.sort(times):
        if not merged or t - merged[-1] > gap:
            merged.append(float(t))
    return tuple(merged)


def _weighted_percentile(values: np.ndarray, weights: np.ndarray, q: float) -> float:
    order = np.argsort(values)
    cumulative = np.cumsum(weights[order])
    return float(values[order][np.searchsorted(cumulative, q / 100 * cumulative[-1])])


@dataclass(frozen=True)
class _Frames:
    """Raw material per 5 ms frame."""

    lossy: bool

    seconds: float
    """Length of one frame."""
    power: np.ndarray
    """High-passed power, averaged over the channels."""
    peak: np.ndarray
    """Highest sample, per channel."""
    first: np.ndarray
    """First and last sample that isn't silent, per channel (0 if the frame is silent)."""
    last: np.ndarray
    clipped: np.ndarray
    """Numbers of the frames that contain clipping."""


def _edge_samples(size: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """First and last non-silent sample of every frame; ``size`` is (frame, sample, channel)."""
    sounding = size >= DROPOUT_PEAK
    first = np.take_along_axis(size, sounding.argmax(axis=1)[:, None], axis=1)[:, 0]
    last_index = size.shape[1] - 1 - sounding[:, ::-1].argmax(axis=1)
    last = np.take_along_axis(size, last_index[:, None], axis=1)[:, 0]
    silent = ~sounding.any(axis=1)
    return np.where(silent, 0, first), np.where(silent, 0, last)


def _read_frames(path: Path) -> _Frames:
    info = probe(path)
    channels, frame = info.channels, max(1, round(info.sample_rate * FRAME_S))
    # The original signal and a high-passed copy side by side, so one decode is enough.
    graph = (
        "[0:a:0]aformat=sample_fmts=flt,asplit[raw][copy];"
        f"[copy]highpass=f={NOISE_HIGHPASS_HZ}[hp];[raw][hp]amerge=inputs=2[out]"
    )
    cmd = [
        find_ffmpeg(), "-hide_banner", "-nostats", "-nostdin", "-v", "error",
        "-i", str(path), "-filter_complex", graph, "-map", "[out]", "-c:a", "pcm_f32le", "-f", "f32le", "-",
    ]
    peaks, powers, firsts, lasts, clipped = [], [], [], [], []
    tail = np.zeros((0, channels), dtype=np.float32)
    position = 0
    with tempfile.TemporaryFile() as log, subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=log) as proc:
        while data := proc.stdout.read(BLOCK_FRAMES * frame * channels * 2 * 4):
            samples = np.frombuffer(data[: len(data) // (channels * 8) * channels * 8], dtype="<f4").reshape(-1, channels * 2)
            raw, voice = samples[:, :channels], samples[:, channels:]

            full = np.abs(np.concatenate((tail, raw))) >= CLIP_LEVEL
            if len(full) >= CLIP_RUN:
                run = np.logical_and.reduce([full[i : len(full) - CLIP_RUN + 1 + i] for i in range(CLIP_RUN)])
                clipped.append((np.flatnonzero(run.any(axis=1)) + position - len(tail)) // frame)
            tail = raw[-(CLIP_RUN - 1):].copy()
            position += len(raw)

            whole = len(raw) // frame
            if whole:
                shape = (whole, frame, channels)
                size = np.abs(raw[: whole * frame]).reshape(shape)
                peaks.append(size.max(axis=1))
                first, last = _edge_samples(size)
                firsts.append(first)
                lasts.append(last)
                powers.append(np.square(voice[: whole * frame], dtype=np.float64).reshape(shape).mean(axis=(1, 2)))
        proc.wait()
        if proc.returncode != 0 or not powers:
            log.seek(0)
            detail = "\n".join(log.read().decode(errors="replace").strip().splitlines()[-5:])
            raise MeasurementError(
                f"{path.name} could not be read. Is it an audio file?\n{detail}",
                f"{path.name} konnte nicht gelesen werden. Ist es eine Audiodatei?\n{detail}",
            )
    return _Frames(
        lossy=info.codec in LOSSY_CODECS,
        seconds=frame / info.sample_rate,
        power=np.concatenate(powers),
        peak=np.concatenate(peaks),
        first=np.concatenate(firsts),
        last=np.concatenate(lasts),
        clipped=np.unique(np.concatenate(clipped)) if clipped else np.array([], dtype=int),
    )


def _speech_level(level: np.ndarray) -> float:
    """Typical level while someone talks. A median, so a loud jingle or one shout doesn't shift it."""
    sounding = level[level > -70]
    if not len(sounding):
        return FLOOR_DB
    return float(np.median(sounding[sounding > np.percentile(sounding, 90) - 10]))


def _find_dropouts(frames: _Frames, speech_db: float) -> np.ndarray:
    edge = 10 ** ((speech_db - DROPOUT_EDGE_DB) / 20)
    longest = DROPOUT_MAX_S / frames.seconds
    found = []
    for peak, first, last in zip(frames.peak.T, frames.first.T, frames.last.T):
        for start, end in _runs(peak < DROPOUT_PEAK):
            if not DROPOUT_MIN_FRAMES <= end - start <= longest or start < 2 or end + 2 > len(peak):
                continue
            before, after = peak[start - 2 : start].max(), peak[end : end + 2].max()
            cut = last[start - 1] >= DROPOUT_JUMP * before or first[end] >= DROPOUT_JUMP * after
            if before >= edge and after >= edge and cut:
                found.append(start * frames.seconds)
    return np.array(found)


def _passages(power: np.ndarray, active: np.ndarray, step: float) -> np.ndarray:
    """Stretches of talking as rows (start window, end window, level in dB), at most 5 s each."""
    talking = active.copy()
    for start, end in _runs(~active):
        if end - start < PASSAGE_PAUSE_S / step:
            talking[start:end] = True
    size = round(PASSAGE_MAX_S / step)
    rows = []
    for start, end in _runs(talking):
        for a in range(start, end, size):
            b = min(a + size, end)
            if (b - a) * step >= PASSAGE_MIN_S and active[a:b].any():
                rows.append((a, b, float(_db(power[a:b][active[a:b]].mean()))))
    return np.array(rows).reshape(-1, 3)


def _level_spread(passages: np.ndarray, step: float) -> tuple[float | None, tuple[Span, ...]]:
    if len(passages) < PASSAGE_MIN_COUNT:
        return None, ()
    levels, weights = passages[:, 2], passages[:, 1] - passages[:, 0]
    low, high = (_weighted_percentile(levels, weights, q) for q in (15, 85))
    spans: list[Span] = []
    for start, end, level in passages:
        if level > (low + high) / 2:
            continue
        if spans and start * step - (spans[-1].start + spans[-1].length) < 2.0:
            spans[-1] = Span(spans[-1].start, end * step - spans[-1].start)
        else:
            spans.append(Span(start * step, (end - start) * step))
    return high - low, tuple(spans)


def analyze(path: str | Path) -> Analysis:
    """Examine the first audio stream of ``path``. The file is only read."""
    path = Path(path)
    frames = _read_frames(path)

    frame_power = np.pad(frames.power, (0, max(0, FRAMES_PER_WINDOW - len(frames.power))))
    count = len(frame_power) // FRAMES_PER_WINDOW
    power = frame_power[: count * FRAMES_PER_WINDOW].reshape(count, -1).mean(axis=1)
    step = frames.seconds * FRAMES_PER_WINDOW
    level = _db(power)
    speech_db = _speech_level(level)

    # Long digital silence is a gap, not a pause between words, and says nothing about noise.
    counted = np.ones(count, dtype=bool)
    for start, end in _runs(level < DIGITAL_SILENCE_DB):
        if (end - start) * step >= SILENCE_MIN_S:
            counted[start:end] = False
    noise_db = float(np.percentile(level[counted], NOISE_PERCENTILE)) if counted.any() else FLOOR_DB

    quiet_below = min(max(noise_db + 6, -70.0), speech_db - 15)
    silences = tuple(
        Span(float(start * step), float((end - start) * step))
        for start, end in _runs(level <= quiet_below)
        if (end - start) * step >= SILENCE_MIN_S
    )
    active = level > max(quiet_below, speech_db - 25)
    spread, quiet_passages = _level_spread(_passages(power, active, step), step)

    return Analysis(
        duration=len(frames.power) * frames.seconds,
        speech_db=speech_db,
        noise_db=noise_db,
        clipping=_merge_times(frames.clipped * frames.seconds, CLIP_MERGE_S),
        silences=silences,
        dropouts=_merge_times(_find_dropouts(frames, speech_db), 0.05),
        level_spread=spread,
        quiet_passages=quiet_passages,
        lossy=frames.lossy,
    )
