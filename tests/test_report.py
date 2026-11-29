import dataclasses
import datetime as dt

import pytest

from audio_help_kit.measure import Measurement, measure
from audio_help_kit.report import build_report, check_loudness, check_mono, check_true_peak
from audio_help_kit.targets import Target, get_target

SPOTIFY = Target(
    key="spotify", name="Spotify", lufs=-14.0, true_peak=-1.0,
    source_url="https://example.org", checked_on=dt.date(2026, 11, 29),
)
FIELDS = {"status", "value", "target", "message_de", "message_en", "recommendation_de", "recommendation_en"}


def m(lufs, tp=-3.0, lra=5.0):
    return Measurement(integrated_lufs=lufs, true_peak_dbtp=tp, loudness_range_lu=lra)


def test_result_has_all_required_fields():
    names = {f.name for f in dataclasses.fields(check_loudness(m(-14), SPOTIFY))}
    assert FIELDS <= names


def test_fine():
    r = check_loudness(m(-14.4), SPOTIFY)
    assert r.status == "ok"
    assert r.value == -14.4 and r.target == -14.0
    assert "Spotify" in r.message_en and "Spotify" in r.message_de


def test_too_quiet_gives_round_gain():
    r = check_loudness(m(-18.2, tp=-8.0), SPOTIFY)
    assert r.status == "problem"
    assert "quieter" in r.message_en and "leiser" in r.message_de
    assert "about 4 dB" in r.recommendation_en
    assert "etwa 4 dB lauter" in r.recommendation_de
    assert "limiter" not in r.recommendation_en  # -8 + 4.2 = -3.8, still below -1


def test_too_quiet_with_little_headroom_needs_limiter():
    r = check_loudness(m(-18.0, tp=-2.0), SPOTIFY)
    assert "limiter" in r.recommendation_en and "Limiter" in r.recommendation_de


def test_slightly_quiet_is_warning():
    assert check_loudness(m(-16.0), SPOTIFY).status == "warning"


def test_too_loud():
    r = check_loudness(m(-9.0), SPOTIFY)
    assert r.status == "problem"
    assert "louder" in r.message_en and "lauter" in r.message_de
    assert "about 5 dB" in r.recommendation_en
    assert "etwa 5 dB leiser" in r.recommendation_de


def test_platform_tolerance_is_used():
    apple = dataclasses.replace(SPOTIFY, name="Apple Podcasts", lufs=-16.0, lufs_tolerance=1.0)
    assert check_loudness(m(-16.9), apple).status == "ok"
    assert check_loudness(m(-17.5), apple).status == "warning"


def test_no_jargon_in_messages():
    for lufs in (-25.0, -14.0, -8.0):
        r = check_loudness(m(lufs), SPOTIFY)
        for text in (r.message_en, r.message_de, r.recommendation_en, r.recommendation_de):
            assert "LUFS" not in text and "LU " not in text


def test_true_peak_ok_warning_problem():
    assert check_true_peak(m(-14, tp=-1.5), SPOTIFY).status == "ok"
    warn = check_true_peak(m(-14, tp=-0.3), SPOTIFY)
    assert warn.status == "warning"
    assert "-1 dB true peak" in warn.recommendation_en
    assert "-1 dB True Peak" in warn.recommendation_de
    assert check_true_peak(m(-14, tp=0.8), SPOTIFY).status == "problem"


def test_report_overall_status_is_worst():
    report = build_report(m(-14.0, tp=0.5), SPOTIFY)
    assert [c.status for c in report.checks] == ["ok", "problem"]
    assert report.status == "problem"


def test_report_from_real_measurement(sine_wav):
    # -20 dBFS stereo sine reads -20 LUFS: 6 dB too quiet for Spotify, peaks -20 + 6 = -14, fine.
    report = build_report(measure(sine_wav(-20.0)), get_target("spotify"))
    loudness, peak = report.checks
    assert loudness.status == "problem"
    assert "about 6 dB" in loudness.recommendation_en
    assert peak.status == "ok"


@pytest.mark.parametrize("lang", ["de", "en"])
def test_language_switch(lang):
    r = check_loudness(m(-20.0), SPOTIFY)
    assert r.message(lang) == (r.message_en if lang == "en" else r.message_de)


def test_mono_hint_only_for_mono(sine_wav):
    mono = build_report(measure(sine_wav(-20.0, channels=1)), SPOTIFY)
    assert [c.check for c in mono.checks] == ["loudness", "true_peak", "mono"]
    assert mono.checks[-1].status == "ok"
    assert "mono" in mono.checks[-1].message_en and "mono" in mono.checks[-1].message_de
    stereo = build_report(measure(sine_wav(-20.0, channels=2)), SPOTIFY)
    assert [c.check for c in stereo.checks] == ["loudness", "true_peak"]
    assert check_mono(m(-14)) is None  # channel count unknown: no hint


def test_stricter_peak_limit_for_loud_files():
    spotify = get_target("spotify")  # -14 LUFS, -1 dBTP, -2 dBTP if louder
    loud = check_true_peak(m(-9.0, tp=-1.5), spotify)
    assert loud.status == "warning" and loud.target == -2.0
    assert "stricter" in loud.recommendation_en and "strengere" in loud.recommendation_de
    # at target loudness (within the margin) the normal -1 dBTP limit applies
    assert check_true_peak(m(-13.7, tp=-1.5), spotify).status == "ok"
    # platforms without the rule are unaffected
    assert check_true_peak(m(-9.0, tp=-1.5), get_target("apple_podcasts")).status == "ok"
