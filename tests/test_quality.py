import subprocess

import numpy as np
import pytest

from audio_help_kit.analyze import Analysis, Span, analyze
from audio_help_kit.quality import check_quality, clock
from conftest import SAMPLE_RATE, speech_like, write_wav


@pytest.fixture
def check(tmp_path):
    """Write a signal, analyze it and return (analysis, findings by name)."""

    def run(signal, name="episode.wav", **kwargs):
        analysis = analyze(write_wav(tmp_path / name, signal, **kwargs))
        return analysis, {c.check: c for c in check_quality(analysis)}

    return run


def at(seconds):
    return int(seconds * SAMPLE_RATE)


def test_clean_recording_is_fine(check):
    _, found = check(speech_like())
    assert list(found) == ["noise", "levels", "clipping", "dropouts", "silence"]
    assert {c.status for c in found.values()} == {"ok"}


@pytest.mark.parametrize("noise_db, status", [(-70, "ok"), (-50, "warning"), (-38, "problem")])
def test_known_noise_floor(check, noise_db, status):
    analysis, found = check(speech_like(noise_db=noise_db))
    assert analysis.noise_db == pytest.approx(noise_db, abs=1.0)
    assert found["noise"].status == status


def test_noise_is_judged_against_the_voice(check):
    """A quiet recording with quiet noise is just as noisy once it is brought to the target loudness."""
    loud, _ = check(speech_like(level_db=-15, noise_db=-45))
    quiet, _ = check(speech_like(level_db=-35, noise_db=-65))
    assert quiet.noise_distance == pytest.approx(loud.noise_distance, abs=0.5)


def test_loud_jingle_does_not_hide_noise(check):
    signal = speech_like(level_db=-30, noise_db=-60)
    before, _ = check(signal)
    signal[: at(4)] *= 10  # 20 dB louder
    assert check(signal)[0].noise_distance == pytest.approx(before.noise_distance, abs=1.5)


def test_rumble_below_the_voice_counts_less(check):
    signal = speech_like()
    rumble = 0.01 * np.sin(2 * np.pi * 20 * np.arange(len(signal)) / SAMPLE_RATE)
    assert check(signal + rumble)[1]["noise"].status == "ok"


def test_no_quiet_moments_is_said_openly(check):
    _, found = check(0.1 * np.sin(2 * np.pi * 440 * np.arange(at(20)) / SAMPLE_RATE))
    assert found["noise"].status == "warning" and "can't be judged" in found["noise"].message_en


def test_clipping_is_found_with_its_time(check):
    signal = speech_like()
    signal[at(12) : at(12.8)] *= 20
    signal[at(30) : at(30.8)] *= 20
    analysis, found = check(signal)
    assert analysis.clipping == pytest.approx((12, 30), abs=0.3)
    assert found["clipping"].status == "warning"
    assert "0:12, 0:30" in found["clipping"].message_de


def test_clipping_in_one_channel_and_across_blocks(tmp_path):
    signal = np.repeat(speech_like(25)[:, None], 2, axis=1)
    signal[at(10) - 2 : at(10) + 1, 1] = 1.0  # exactly over the 10 s block border
    raw = (np.clip(signal, -1, 32767 / 32768) * 32768).astype("<i2").tobytes()
    path = tmp_path / "stereo.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "s16le", "-ar", str(SAMPLE_RATE), "-ac", "2", "-i", "-", str(path)], input=raw, check=True)
    assert [round(t) for t in analyze(path).clipping] == [10]


def test_full_scale_without_clipping_is_fine(check):
    signal = speech_like()
    assert check(signal / np.abs(signal).max())[1]["clipping"].status == "ok"


def test_dropouts_are_found_but_pauses_are_not(check):
    signal = speech_like(noise_db=-120)  # pauses are completely silent, as after a noise gate
    assert check(signal)[1]["dropouts"].status == "ok"
    for start in (4.1037, 15.1037):
        signal[at(start) : at(start + 0.05)] = 0
    analysis, found = check(signal)
    assert analysis.dropouts == pytest.approx((4.1037, 15.1037), abs=0.02)
    assert found["dropouts"].status == "warning"


def test_long_gap(check):
    signal = speech_like(noise_db=-70)
    gap = np.random.default_rng(2).standard_normal(at(8)) * 10 ** (-70 / 20)  # room noise, not digital silence
    analysis, found = check(np.concatenate((signal[: at(18)], gap, signal[at(18) :])))
    [silence] = analysis.silences
    assert silence.start == pytest.approx(18, abs=1) and silence.length == pytest.approx(8, abs=1)
    assert found["silence"].status == "warning"
    assert found["noise"].status == "ok"


def test_level_differences_between_passages(check):
    signal = speech_like(60)
    for start in (15, 45):
        signal[at(start) : at(start + 15)] *= 10 ** (-9 / 20)
    analysis, found = check(signal)
    assert analysis.level_spread == pytest.approx(9, abs=1)
    assert found["levels"].status == "warning"
    assert [round(s.start / 15) for s in analysis.quiet_passages] == [1, 3]


def test_too_little_speech_gives_no_level_finding(check):
    assert "levels" not in check(speech_like(6))[1]


@pytest.mark.parametrize("seconds", [0.02, 0.5, 11])
def test_short_files_do_not_crash(check, seconds):
    check(speech_like(seconds))


@pytest.mark.parametrize("suffix, codec, channels", [(".mp3", "libmp3lame", 2), (".m4a", "aac", 1), (".flac", "flac", 6)])
def test_other_formats(tmp_path, suffix, codec, channels):
    wav = write_wav(tmp_path / "in.wav", speech_like(noise_db=-50))
    out = tmp_path / f"out{suffix}"
    subprocess.run(["ffmpeg", "-v", "error", "-i", str(wav), "-ac", str(channels), "-c:a", codec, str(out)], check=True)
    analysis = analyze(out)
    assert analysis.duration == pytest.approx(40, abs=0.2)
    assert analysis.noise_distance == pytest.approx(analyze(wav).noise_distance, abs=2)
    assert analysis.lossy == (suffix != ".flac")
    if analysis.lossy:
        clipping = next(c for c in check_quality(analysis) if c.check == "clipping")
        assert "WAV" in clipping.recommendation_de and "WAV" in clipping.recommendation_en


def test_messages_have_no_jargon_and_shorten_long_lists():
    bad = Analysis(
        duration=4000, speech_db=-20, noise_db=-40, clipping=tuple(range(0, 80, 10)), silences=(Span(3700, 40),),
        dropouts=(1.0, 2.0), level_spread=12, quiet_passages=(Span(65, 5),),
    )
    found = {c.check: c for c in check_quality(bad)}
    assert {k: c.status for k, c in found.items()} == {
        "noise": "problem", "levels": "problem", "clipping": "problem", "dropouts": "warning", "silence": "problem",
    }
    assert "und 3 weitere" in found["clipping"].message_de and "and 3 more" in found["clipping"].message_en
    assert "1:01:40" in found["silence"].message_de
    for c in found.values():
        for text in (c.message_de, c.message_en, c.recommendation_de, c.recommendation_en):
            assert text and not any(word in text for word in ("LUFS", "dBFS", "RMS", "SNR"))


def test_clock():
    assert [clock(s) for s in (0, 75, 3675)] == ["0:00", "1:15", "1:01:15"]
