"""Command line interface: `audio-help-kit check` and `audio-help-kit fix`.

German by default, `--lang en` for English.
"""

from __future__ import annotations

from pathlib import Path

import typer

from . import __version__
from .measure import FFmpegNotFoundError, Measurement, MeasurementError, find_ffmpeg
from .normalize import NormalizeError, normalize
from .quality import examine
from .report import CheckResult, Report, Status, build_report, worst_status
from .targets import Target, UnknownPlatformError, available_platforms, get_target

app = typer.Typer(
    add_completion=False,
    no_args_is_help=True,
    help="Loudness check and normalization for podcasts. / Lautheits-Check und Normalisierung für Podcasts.",
)

STATUS_LABEL = {
    "de": {"ok": "In Ordnung", "warning": "Achtung", "problem": "Problem"},
    "en": {"ok": "OK", "warning": "Warning", "problem": "Problem"},
}
STATUS_COLOR = {"ok": typer.colors.GREEN, "warning": typer.colors.YELLOW, "problem": typer.colors.RED}
CHECK_LABEL = {
    "de": {
        "loudness": "Lautstärke", "true_peak": "Spitzen", "mono": "Kanäle", "noise": "Hintergrund",
        "levels": "Gleichmäßigkeit", "clipping": "Übersteuerung", "dropouts": "Aussetzer", "silence": "Lücken",
    },
    "en": {
        "loudness": "Loudness", "true_peak": "Peaks", "mono": "Channels", "noise": "Background",
        "levels": "Evenness", "clipping": "Clipping", "dropouts": "Dropouts", "silence": "Gaps",
    },
}
TEXT = {
    "de": {
        "measured": "Gemessen: Lautheit {i} LUFS, höchste Spitze {tp} dBTP, Schwankung {lra} LU",
        "unverified": "Hinweis: {name} veröffentlicht keinen offiziellen Zielwert. Der Wert ist eine Empfehlung von Audio Help Kit.",
        "recording": "Klang der Aufnahme",
        "before": "Vorher",
        "after": "Nachher",
        "written": "Neue Datei gespeichert: {path}",
        "untouched": "Deine Originaldatei wurde nicht verändert.",
        "replaced": "Eine frühere normalisierte Fassung mit diesem Namen wurde ersetzt.",
        "gain": "Lautstärke geändert um {gain} dB.",
        "limited": "Die lautesten Spitzen wurden mit einem Limiter abgefangen, damit nichts verzerrt.",
        "lossy": "Die Datei wurde dafür neu kodiert. Bei MP3 oder AAC kostet das ein klein wenig Qualität. "
                 "Wenn du die unkomprimierte Fassung (z. B. WAV) noch hast, normalisiere lieber die.",
        "missed": "Das Ziel wurde nicht ganz erreicht. Prüfe die neue Datei, bevor du sie hochlädst.",
        "fix_all": "`fix` braucht genau eine Plattform, z. B. --platform spotify. "
                   "Für eine Übersicht über alle Plattformen nutze `check --platform all`.",
        "lang": "Unbekannte Sprache '{lang}'. Möglich sind: de, en",
        "not_found": "Datei nicht gefunden: {path}",
        "write_failed": "Die neue Datei konnte nicht geschrieben werden:",
    },
    "en": {
        "measured": "Measured: loudness {i} LUFS, highest peak {tp} dBTP, variation {lra} LU",
        "unverified": "Note: {name} publishes no official target. The value is a recommendation by Audio Help Kit.",
        "recording": "Sound of the recording",
        "before": "Before",
        "after": "After",
        "written": "New file saved: {path}",
        "untouched": "Your original file was not changed.",
        "replaced": "An earlier normalized version with this name was replaced.",
        "gain": "Level changed by {gain} dB.",
        "limited": "The loudest peaks were caught with a limiter so nothing distorts.",
        "lossy": "The file had to be encoded again for this. With MP3 or AAC that costs a tiny bit of "
                 "quality. If you still have the uncompressed version (e.g. WAV), normalize that instead.",
        "missed": "The target was not quite reached. Check the new file before you upload it.",
        "fix_all": "`fix` needs exactly one platform, e.g. --platform spotify. "
                   "For an overview of all platforms use `check --platform all`.",
        "lang": "Unknown language '{lang}'. Available: de, en",
        "not_found": "File not found: {path}",
        "write_failed": "The new file could not be written:",
    },
}

def _version_callback(value: bool) -> None:
    if value:
        typer.echo(f"audio-help-kit {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    version: bool = typer.Option(
        False, "--version", callback=_version_callback, is_eager=True,
        help="Show the version and exit. / Version anzeigen.",
    ),
) -> None:
    """Loudness check and normalization for podcasts. / Lautheits-Check und Normalisierung für Podcasts."""


LANG_OPTION = typer.Option("de", "--lang", "-l", help="de (Deutsch) or en (English)")
PLATFORM_HELP = "Platform / Plattform: " + ", ".join(available_platforms())


def _num(value: float, lang: str, signed: bool = False) -> str:
    text = f"{value:+.1f}" if signed else f"{value:.1f}"
    return text.replace(".", ",") if lang == "de" else text


def _fail(message: str, code: int = 1) -> None:
    typer.secho(message, fg=typer.colors.RED, err=True)
    raise typer.Exit(code)


def _check_lang(lang: str) -> str:
    lang = lang.lower()
    if lang not in TEXT:
        _fail(TEXT["de"]["lang"].format(lang=lang) + "\n" + TEXT["en"]["lang"].format(lang=lang), 2)
    return lang


def _startup(lang: str) -> None:
    """ffmpeg must be there before anything else happens."""
    try:
        find_ffmpeg()
        find_ffmpeg("ffprobe")
    except FFmpegNotFoundError as exc:
        _fail(exc.message_en if lang == "en" else exc.message_de, 2)


def _target(name: str, lang: str) -> Target:
    try:
        return get_target(name)
    except UnknownPlatformError as exc:
        _fail(exc.message_en if lang == "en" else exc.message_de, 2)
        raise  # unreachable, keeps type checkers happy


def _examine(file: Path, lang: str) -> tuple[Measurement, list[CheckResult]]:
    try:
        return examine(file)
    except FileNotFoundError:
        _fail(TEXT[lang]["not_found"].format(path=file))
    except MeasurementError as exc:
        _fail(exc.message_en if lang == "en" else exc.message_de)
    raise AssertionError("unreachable")


def _print_measurement(m: Measurement, lang: str, indent: str = "") -> None:
    line = TEXT[lang]["measured"].format(
        i=_num(m.integrated_lufs, lang), tp=_num(m.true_peak_dbtp, lang), lra=_num(m.loudness_range_lu, lang)
    )
    typer.secho(indent + line, dim=True)


def _print_check(check: CheckResult, lang: str) -> None:
    label = CHECK_LABEL[lang].get(check.check, check.check)
    typer.echo(f"  {label}: {check.message(lang)}")
    typer.echo(f"    → {check.recommendation(lang)}")


FILE_LEVEL_CHECKS = {"mono"}
"""Findings about the file itself, not about a platform: printed once, not per platform."""


def _print_file_notes(report: Report, lang: str) -> None:
    for check in report.checks:
        if check.check in FILE_LEVEL_CHECKS:
            _print_check(check, lang)


def _print_heading(heading: str, status: Status, lang: str) -> None:
    typer.echo("")
    typer.secho(f"{heading}  ", bold=True, nl=False)
    typer.secho(f"● {STATUS_LABEL[lang][status]}", fg=STATUS_COLOR[status], bold=True)


def _print_report(report: Report, lang: str, title: str | None = None, show_measurement: bool = False) -> None:
    _print_heading(title or report.target.name, report.status, lang)
    if show_measurement:
        _print_measurement(report.measurement, lang, indent="  ")
    for check in report.checks:
        if check.check not in FILE_LEVEL_CHECKS:
            _print_check(check, lang)
    if not report.target.verified:
        typer.secho("  " + TEXT[lang]["unverified"].format(name=report.target.name), dim=True)


@app.command()
def check(
    file: Path = typer.Argument(..., help="Audio file (WAV, MP3, M4A, ...) / Audiodatei"),
    platform: str = typer.Option("spotify", "--platform", "-p", help=PLATFORM_HELP + ", all"),
    lang: str = LANG_OPTION,
) -> None:
    """Check an episode against a platform's loudness target. / Prüft eine Folge gegen das Ziel einer Plattform."""
    lang = _check_lang(lang)
    _startup(lang)
    targets = (
        [get_target(k) for k in available_platforms()]
        if platform.lower() == "all"
        else [_target(platform, lang)]
    )
    measurement, quality = _examine(file, lang)
    reports = [build_report(measurement, target) for target in targets]
    typer.secho(file.name, bold=True)
    _print_measurement(measurement, lang)
    _print_file_notes(reports[0], lang)
    for report in reports:
        _print_report(report, lang)
    _print_heading(TEXT[lang]["recording"], worst_status(quality), lang)
    for finding in quality:
        _print_check(finding, lang)


@app.command()
def fix(
    file: Path = typer.Argument(..., help="Audio file (WAV, MP3, M4A, ...) / Audiodatei"),
    platform: str = typer.Option("spotify", "--platform", "-p", help=PLATFORM_HELP),
    lang: str = LANG_OPTION,
) -> None:
    """Normalize an episode to a platform. Writes a new *_normalized file. / Normalisiert eine Folge, als neue Datei."""
    lang = _check_lang(lang)
    _startup(lang)
    if platform.lower() == "all":
        _fail(TEXT[lang]["fix_all"], 2)
    target = _target(platform, lang)
    t = TEXT[lang]
    try:
        result = normalize(file, target)
    except FileNotFoundError:
        _fail(t["not_found"].format(path=file))
    except MeasurementError as exc:
        _fail(exc.message_en if lang == "en" else exc.message_de)
    except NormalizeError as exc:
        _fail(f"{t['write_failed']}\n{exc}")

    typer.secho(file.name, bold=True)
    before = build_report(result.before, target)
    _print_file_notes(before, lang)
    _print_report(before, lang, f"{t['before']} ({target.name})", show_measurement=True)
    _print_report(build_report(result.after, target), lang, f"{t['after']} ({target.name})", show_measurement=True)

    typer.echo("")
    typer.echo(t["gain"].format(gain=_num(result.gain_db, lang, signed=True)))
    if result.limited:
        typer.echo(t["limited"])
    if result.lossy_reencode:
        typer.secho(t["lossy"], fg=typer.colors.YELLOW)
    if not result.reached_target:
        typer.secho(t["missed"], fg=typer.colors.RED)
    typer.secho(t["written"].format(path=result.output_path), fg=typer.colors.GREEN, bold=True)
    if result.replaced_existing:
        typer.echo(t["replaced"])
    typer.echo(t["untouched"])


@app.command("app")
def app_command(
    port: int = typer.Option(0, "--port", help="Port (0 = pick a free one) / Port (0 = freien wählen)"),
    no_browser: bool = typer.Option(False, "--no-browser", help="Don't open the browser / Browser nicht öffnen"),
    lang: str = LANG_OPTION,
) -> None:
    """Start the app in your browser (runs only on this computer). / Startet die App im Browser (nur auf diesem Computer)."""
    from .webapp import ffmpeg_available, run_app

    lang = _check_lang(lang)
    if not ffmpeg_available():
        hint = FFmpegNotFoundError()
        typer.secho(hint.message_en if lang == "en" else hint.message_de, fg=typer.colors.YELLOW, err=True)
    run_app(port, open_browser=not no_browser, lang=lang)


if __name__ == "__main__":
    app()
