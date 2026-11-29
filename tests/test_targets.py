import datetime as dt

import pytest

from audio_help_kit import targets as t

EXPECTED = ["spotify", "apple_podcasts", "youtube", "amazon_music", "deezer"]


def test_shipped_file_has_all_platforms():
    assert t.available_platforms() == EXPECTED


def test_every_entry_has_source_and_date():
    for target in t.load_targets().values():
        assert target.source_url.startswith("https://")
        assert isinstance(target.checked_on, dt.date)
        assert -30 < target.lufs < 0
        assert target.true_peak <= 0


def test_get_target_by_key_and_display_name():
    assert t.get_target("spotify").lufs == -14.0
    assert t.get_target("Apple Podcasts").key == "apple_podcasts"
    assert t.get_target("apple-podcasts").lufs_tolerance == 1.0


def test_unknown_platform_lists_available():
    with pytest.raises(t.UnknownPlatformError) as exc:
        t.get_target("soundcloud")
    assert "soundcloud" in str(exc.value)
    for key in EXPECTED:
        assert key in exc.value.message_en
        assert key in exc.value.message_de


def test_missing_field_is_reported(tmp_path):
    bad = tmp_path / "platforms.yaml"
    bad.write_text("foo:\n  name: Foo\n  lufs: -14\n")
    with pytest.raises(t.TargetsFileError, match="true_peak"):
        t.load_targets(bad)


def test_custom_file(tmp_path):
    custom = tmp_path / "platforms.yaml"
    custom.write_text(
        "radio:\n  name: Radio\n  lufs: -23\n  true_peak: -1\n"
        "  source_url: https://example.org\n  checked_on: 2026-01-01\n"
    )
    target = t.get_target("radio", custom)
    assert target.lufs == -23.0 and target.verified is False


def test_maintainer_set_platforms_use_podcast_norm():
    for key in ("youtube", "amazon_music", "deezer"):
        target = t.get_target(key)
        assert (target.lufs, target.true_peak) == (-16.0, -1.0)
        assert target.verified is False
        assert "maintainer" in target.note


def test_true_peak_if_louder():
    spotify = t.get_target("spotify")
    assert spotify.true_peak_if_louder == -2.0
    assert spotify.true_peak_limit(-14.0) == -1.0
    assert spotify.true_peak_limit(-13.6) == -1.0  # within margin
    assert spotify.true_peak_limit(-10.0) == -2.0
    assert t.get_target("apple_podcasts").true_peak_limit(-10.0) == -1.0
