import hashlib

from typer.testing import CliRunner

from audio_help_kit import measure as measure_module
from audio_help_kit.cli import app
from audio_help_kit.measure import measure

runner = CliRunner()


def test_check_default_german(sine_wav):
    result = runner.invoke(app, ["check", str(sine_wav(-20.0)), "--platform", "spotify"])
    assert result.exit_code == 0, result.output
    assert "Spotify" in result.output
    assert "leiser" in result.output and "etwa 6 dB lauter" in result.output


def test_check_english(sine_wav):
    result = runner.invoke(app, ["check", str(sine_wav(-20.0)), "-p", "spotify", "--lang", "en"])
    assert result.exit_code == 0, result.output
    assert "quieter" in result.output and "about 6 dB" in result.output


def test_check_all_platforms(sine_wav):
    result = runner.invoke(app, ["check", str(sine_wav(-20.0, channels=1)), "--platform", "all", "--lang", "en"])
    assert result.exit_code == 0, result.output
    for name in ("Spotify", "Apple Podcasts", "YouTube", "Amazon Music", "Deezer"):
        assert name in result.output
    assert result.output.count("mono (one channel)") == 1  # file note printed once
    assert "publishes no official target" in result.output  # unverified platforms flagged


def test_unknown_platform_lists_available(sine_wav):
    result = runner.invoke(app, ["check", str(sine_wav(-20.0)), "--platform", "soundcloud"])
    assert result.exit_code == 2
    assert "Unbekannte Plattform" in result.output and "apple_podcasts" in result.output


def test_missing_file():
    result = runner.invoke(app, ["check", "does_not_exist.wav", "--lang", "en"])
    assert result.exit_code == 1
    assert "File not found" in result.output


def test_missing_ffmpeg(monkeypatch, sine_wav):
    path = sine_wav(-20.0)
    monkeypatch.setattr(measure_module.shutil, "which", lambda name: None)
    result = runner.invoke(app, ["check", str(path)])
    assert result.exit_code == 2
    assert "ffmpeg" in result.output and "brew install ffmpeg" in result.output


def test_fix_writes_new_file_and_shows_before_after(sine_wav):
    src = sine_wav(-20.0)
    original = hashlib.sha256(src.read_bytes()).hexdigest()
    result = runner.invoke(app, ["fix", str(src), "--platform", "spotify"])
    assert result.exit_code == 0, result.output
    assert "Vorher" in result.output and "Nachher" in result.output
    out = src.with_name(src.stem + "_normalized.wav")
    assert out.is_file() and str(out) in result.output.replace("\n", "")
    assert abs(measure(out).integrated_lufs - (-14.0)) <= 0.5
    assert hashlib.sha256(src.read_bytes()).hexdigest() == original


def test_fix_english(sine_wav):
    result = runner.invoke(app, ["fix", str(sine_wav(-20.0)), "-p", "apple_podcasts", "-l", "en"])
    assert result.exit_code == 0, result.output
    assert "Before" in result.output and "After" in result.output and "was not changed" in result.output


def test_fix_refuses_all(sine_wav):
    result = runner.invoke(app, ["fix", str(sine_wav(-20.0)), "--platform", "all"])
    assert result.exit_code == 2
    assert "genau eine Plattform" in result.output


def test_bad_language(sine_wav):
    result = runner.invoke(app, ["check", str(sine_wav(-20.0)), "--lang", "fr"])
    assert result.exit_code == 2


def test_fix_twice_says_replaced(sine_wav):
    src = sine_wav(-20.0)
    runner.invoke(app, ["fix", str(src), "-p", "spotify", "-l", "en"])
    result = runner.invoke(app, ["fix", str(src), "-p", "apple_podcasts", "-l", "en"])
    assert result.exit_code == 0, result.output
    assert "earlier normalized version" in result.output


def test_version():
    from audio_help_kit import __version__

    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert result.output.strip() == f"audio-help-kit {__version__}"


def test_app_command_starts_server(monkeypatch):
    calls = {}
    monkeypatch.setattr("audio_help_kit.webapp.run_app", lambda port, open_browser, lang: calls.update(port=port, open_browser=open_browser, lang=lang))
    result = runner.invoke(app, ["app", "--no-browser", "--port", "8123", "--lang", "en"])
    assert result.exit_code == 0, result.output
    assert calls == {"port": 8123, "open_browser": False, "lang": "en"}


def test_check_reports_the_recording_once(sine_wav):
    result = runner.invoke(app, ["check", str(sine_wav(-20.0)), "--platform", "all"])
    assert result.exit_code == 0, result.output
    assert result.output.count("Klang der Aufnahme") == 1
    assert "Hintergrund:" in result.output and "Aussetzer:" in result.output
