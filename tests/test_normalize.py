import hashlib
import shutil
import subprocess

import pytest

from audio_help_kit.measure import measure, probe
from audio_help_kit.normalize import LOUDNESS_TOLERANCE, normalize, output_path_for
from audio_help_kit.targets import get_target

SPOTIFY = get_target("spotify")    # -14 LUFS, -1 dBTP
APPLE = get_target("apple_podcasts")  # -16 LUFS, -1 dBTP


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def assert_on_target(result, target):
    assert result.after.integrated_lufs == pytest.approx(target.lufs, abs=0.5)
    assert result.after.true_peak_dbtp <= target.true_peak
    assert result.reached_target
    # the file on disk really measures like that
    again = measure(result.output_path)
    assert again.integrated_lufs == pytest.approx(target.lufs, abs=0.5)


def test_quiet_sine_raised_to_spotify(sine_wav):
    src = sine_wav(-20.0)  # reads -20 LUFS, peaks -20: +6 dB fits under -1 dBTP
    original = sha256(src)
    result = normalize(src, SPOTIFY)

    assert_on_target(result, SPOTIFY)
    assert abs(result.after.integrated_lufs - SPOTIFY.lufs) <= LOUDNESS_TOLERANCE
    assert result.gain_db == pytest.approx(6.0, abs=0.5)
    assert not result.limited
    assert result.output_path == src.with_name(src.stem + "_normalized.wav")
    assert sha256(src) == original, "original must not change"


def test_loud_sine_lowered(sine_wav):
    src = sine_wav(-3.0)  # reads -3 LUFS: far too loud
    result = normalize(src, APPLE)
    assert_on_target(result, APPLE)
    assert result.gain_db == pytest.approx(-13.0, abs=0.5)
    assert not result.limited


def test_peaks_get_limited(burst_wav):
    src = burst_wav()
    before = measure(src)
    original = sha256(src)
    # sanity: plain gain would push the bursts well over the limit
    assert before.true_peak_dbtp + (SPOTIFY.lufs - before.integrated_lufs) > 0

    result = normalize(src, SPOTIFY)
    assert result.limited
    assert_on_target(result, SPOTIFY)
    assert sha256(src) == original


def test_format_is_kept(sine_wav):
    src = sine_wav(-20.0, channels=1)
    result = normalize(src, SPOTIFY)
    a, b = probe(src), probe(result.output_path)
    assert (b.codec, b.sample_rate, b.channels) == (a.codec, a.sample_rate, a.channels)
    assert not result.lossy_reencode


def test_no_partial_file_left(sine_wav):
    src = sine_wav(-20.0)
    normalize(src, SPOTIFY)
    assert sorted(p.name for p in src.parent.iterdir()) == sorted([src.name, output_path_for(src).name])


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="needs ffmpeg")
def test_mp3_stays_mp3(sine_wav, tmp_path):
    wav = sine_wav(-24.0, channels=1)
    mp3 = tmp_path / "episode.mp3"
    enc = subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(wav), "-c:a", "libmp3lame", "-b:a", "128k", str(mp3)],
        capture_output=True,
    )
    if enc.returncode != 0:
        pytest.skip("ffmpeg has no MP3 encoder")
    result = normalize(mp3, APPLE)
    assert result.output_path.name == "episode_normalized.mp3"
    info = probe(result.output_path)
    assert (info.codec, info.sample_rate, info.channels) == ("mp3", 48000, 1)
    assert info.bit_rate == pytest.approx(128_000, rel=0.1)
    assert result.lossy_reencode
    assert_on_target(result, APPLE)


def test_output_name():
    assert output_path_for("/x/My Episode 12.m4a").name == "My Episode 12_normalized.m4a"


def test_m4a_stays_m4a(sine_wav, tmp_path):
    wav = sine_wav(-24.0)
    m4a = tmp_path / "episode.m4a"
    enc = subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(wav), "-c:a", "aac", "-b:a", "128k", str(m4a)],
        capture_output=True,
    )
    if enc.returncode != 0:
        pytest.skip("ffmpeg has no AAC encoder")
    result = normalize(m4a, SPOTIFY)
    assert result.output_path.name == "episode_normalized.m4a"
    info = probe(result.output_path)
    assert (info.codec, info.sample_rate, info.channels) == ("aac", 48000, 2)
    assert result.lossy_reencode
    assert_on_target(result, SPOTIFY)


def test_second_run_replaces_own_output_only(sine_wav):
    src = sine_wav(-20.0)
    original = sha256(src)
    first = normalize(src, SPOTIFY)
    assert not first.replaced_existing
    second = normalize(src, APPLE)
    assert second.replaced_existing and second.output_path == first.output_path
    assert measure(second.output_path).integrated_lufs == pytest.approx(APPLE.lufs, abs=0.5)
    assert sha256(src) == original
