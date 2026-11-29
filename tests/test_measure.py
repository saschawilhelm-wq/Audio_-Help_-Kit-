import pytest

from audio_help_kit import measure as m
from conftest import expected_sine_lufs


@pytest.mark.parametrize("level_dbfs", [-6.0, -20.0, -30.0])
def test_stereo_sine_loudness_and_peak(sine_wav, level_dbfs):
    result = m.measure(sine_wav(level_dbfs, channels=2))
    assert result.integrated_lufs == pytest.approx(expected_sine_lufs(level_dbfs, 2), abs=0.5)
    assert result.true_peak_dbtp == pytest.approx(level_dbfs, abs=0.5)
    assert result.loudness_range_lu == pytest.approx(0.0, abs=0.5)  # steady tone, no variation


def test_mono_sine_reads_3_lu_lower_than_stereo(sine_wav):
    result = m.measure(sine_wav(-20.0, channels=1))
    assert result.channels == 1
    assert result.integrated_lufs == pytest.approx(expected_sine_lufs(-20.0, 1), abs=0.5)


def test_mono_sine_dual_mono_matches_stereo(sine_wav):
    result = m.measure(sine_wav(-20.0, channels=1), dual_mono=True)
    assert result.integrated_lufs == pytest.approx(expected_sine_lufs(-20.0, 2), abs=0.5)


def test_missing_ffmpeg_gives_install_hint(monkeypatch, sine_wav):
    path = sine_wav(-20.0)
    monkeypatch.setattr(m.shutil, "which", lambda name: None)
    with pytest.raises(m.FFmpegNotFoundError) as exc:
        m.measure(path)
    assert "brew install ffmpeg" in exc.value.message_en
    assert "winget install ffmpeg" in exc.value.message_de


def test_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        m.measure(tmp_path / "nope.wav")


def test_unreadable_file(tmp_path):
    bad = tmp_path / "not_audio.wav"
    bad.write_text("this is not audio")
    with pytest.raises(m.MeasurementError):
        m.measure(bad)


def test_silent_file(sine_wav):
    with pytest.raises(m.MeasurementError, match="silent"):
        m.measure(sine_wav(-200.0, seconds=2))


def test_parse_summary():
    log = """
[Parsed_ebur128_0 @ 0x1] Summary:

  Integrated loudness:
    I:         -18.2 LUFS
    Threshold: -28.4 LUFS

  Loudness range:
    LRA:         6.3 LU
    Threshold: -38.4 LUFS
    LRA low:   -22.0 LUFS
    LRA high:  -15.7 LUFS

  True peak:
    Peak:       -0.4 dBFS
"""
    assert m.parse_ebur128_summary(log) == m.Measurement(-18.2, -0.4, 6.3)


def test_channel_count(sine_wav):
    assert m.measure(sine_wav(-20.0, channels=2)).channels == 2


def test_probe(sine_wav):
    info = m.probe(sine_wav(-20.0, channels=1))
    assert (info.codec, info.sample_rate, info.channels) == ("pcm_s24le", 48000, 1)
