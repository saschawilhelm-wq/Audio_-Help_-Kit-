"""Turn a measurement and a platform target into plain-language findings (German and English).

Every check returns a CheckResult with the same fields, so later checks
(noise floor, clipping, ...) can be reported the same way.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from .measure import Measurement
from .targets import Target

Status = Literal["ok", "warning", "problem"]
_SEVERITY = {"ok": 0, "warning": 1, "problem": 2}

DEFAULT_LUFS_TOLERANCE = 1.0
"""Allowed deviation in LU when the platform states none."""
PROBLEM_DEVIATION = 3.0
"""Loudness deviation in LU from which a mismatch is a problem rather than a warning."""


@dataclass(frozen=True)
class CheckResult:
    check: str
    status: Status
    value: float
    target: float
    message_de: str
    message_en: str
    recommendation_de: str
    recommendation_en: str

    def message(self, lang: str = "de") -> str:
        return self.message_en if lang == "en" else self.message_de

    def recommendation(self, lang: str = "de") -> str:
        return self.recommendation_en if lang == "en" else self.recommendation_de


def worst_status(checks: list[CheckResult]) -> Status:
    return max((c.status for c in checks), key=_SEVERITY.__getitem__, default="ok")


@dataclass(frozen=True)
class Report:
    target: Target
    measurement: Measurement
    checks: list[CheckResult] = field(default_factory=list)

    @property
    def status(self) -> Status:
        """Worst status of all checks."""
        return worst_status(self.checks)


def _about_db(diff: float) -> int:
    """A round number of dB a podcaster can dial in, at least 1."""
    return max(1, round(abs(diff)))


def _num(value: float, lang: str) -> str:
    """Short number: -1 instead of -1.0, decimal comma in German."""
    text = f"{value:.0f}" if float(value).is_integer() else f"{value:.1f}"
    return text.replace(".", ",") if lang == "de" else text


def check_loudness(measurement: Measurement, target: Target) -> CheckResult:
    """Is the episode as loud as the platform recommends?"""
    value = measurement.integrated_lufs
    diff = value - target.lufs  # negative: too quiet
    tolerance = target.lufs_tolerance if target.lufs_tolerance is not None else DEFAULT_LUFS_TOLERANCE
    platform = target.name
    n = _about_db(diff)

    if abs(diff) <= tolerance:
        return CheckResult(
            "loudness", "ok", value, target.lufs,
            message_de=f"Die Lautstärke deiner Folge passt für {platform}.",
            message_en=f"The loudness of your episode is right for {platform}.",
            recommendation_de="Hier ist nichts zu tun.",
            recommendation_en="Nothing to do here.",
        )

    status: Status = "problem" if abs(diff) > PROBLEM_DEVIATION else "warning"

    if diff < 0:
        rec_de = f"Mach sie um etwa {n} dB lauter."
        rec_en = f"Raise the level by about {n} dB."
        if measurement.true_peak_dbtp - diff > target.true_peak:
            rec_de += (
                " Dabei würden die lautesten Stellen über die Grenze gehen, du brauchst also "
                "zusätzlich einen Limiter, der die Spitzen abfängt."
            )
            rec_en += (
                " That would push the loudest moments over the limit, so you also need a "
                "limiter to catch the peaks."
            )
        return CheckResult(
            "loudness", status, value, target.lufs,
            message_de=(
                f"Deine Folge ist leiser, als {platform} empfiehlt. Deine Hörerinnen und Hörer "
                "müssen lauter drehen, und neben anderen Podcasts klingt sie schwächer."
            ),
            message_en=(
                f"Your episode is quieter than {platform} recommends. Listeners have to turn "
                "up the volume, and it sounds weaker next to other podcasts."
            ),
            recommendation_de=rec_de,
            recommendation_en=rec_en,
        )

    return CheckResult(
        "loudness", status, value, target.lufs,
        message_de=(
            f"Deine Folge ist lauter, als {platform} empfiehlt. Viele Apps drehen sie automatisch "
            "leiser, und wenn sie mit viel Kompressor oder Limiter laut gemacht wurde, klingt sie "
            "dann gequetscht, ohne lauter zu sein."
        ),
        message_en=(
            f"Your episode is louder than {platform} recommends. Many apps turn it down "
            "automatically, and if it was made loud with a lot of compression or limiting, it "
            "then just sounds squashed without being any louder."
        ),
        recommendation_de=(
            f"Mach sie um etwa {n} dB leiser. Wenn du sie mit Kompressor oder Limiter laut "
            "gemacht hast, nimm davon weniger."
        ),
        recommendation_en=(
            f"Lower the level by about {n} dB. If you used a compressor or limiter to make it "
            "loud, use less of it."
        ),
    )


def check_true_peak(measurement: Measurement, target: Target) -> CheckResult:
    """Do the loudest moments stay below the platform's limit?"""
    value = measurement.true_peak_dbtp
    limit = target.true_peak_limit(measurement.integrated_lufs)
    stricter = limit != target.true_peak
    platform = target.name

    if value <= limit:
        return CheckResult(
            "true_peak", "ok", value, limit,
            message_de="Deine lautesten Stellen bleiben unter der Grenze, da verzerrt nichts.",
            message_en="Your loudest moments stay below the limit, nothing will distort.",
            recommendation_de="Hier ist nichts zu tun.",
            recommendation_en="Nothing to do here.",
        )

    n = _about_db(value - limit)
    rec_de = (
        f"Senke die Spitzen um etwa {n} dB, am besten mit einem Limiter, "
        f"eingestellt auf {_num(limit, 'de')} dB True Peak."
    )
    rec_en = (
        f"Bring the peaks down by about {n} dB, ideally with a limiter "
        f"set to {_num(limit, 'en')} dB true peak."
    )
    if stricter:
        rec_de = (
            f"Weil deine Folge lauter ist, als {platform} empfiehlt, gilt dort eine strengere Grenze "
            f"von {_num(limit, 'de')} dB True Peak. Am einfachsten: Mach die Folge auf die empfohlene "
            f"Lautstärke leiser (siehe oben), dann reichen {_num(target.true_peak, 'de')} dB. "
            "Sonst: " + rec_de
        )
        rec_en = (
            f"Because your episode is louder than {platform} recommends, {platform} asks for a stricter "
            f"limit of {_num(limit, 'en')} dB true peak. Easiest fix: lower the episode to the recommended "
            f"loudness (see above), then {_num(target.true_peak, 'en')} dB is enough. "
            "Otherwise: " + rec_en[0].lower() + rec_en[1:]
        )
    if value > 0.0:
        return CheckResult(
            "true_peak", "problem", value, limit,
            message_de=(
                "Deine lautesten Stellen gehen über das Maximum, das eine Audiodatei abbilden kann. "
                "Das kann hörbar kratzen, und beim Umwandeln der Datei wird es schlimmer."
            ),
            message_en=(
                "Your loudest moments go over the maximum an audio file can hold. That can "
                "cause audible crackling, and it gets worse when the file is converted."
            ),
            recommendation_de=rec_de,
            recommendation_en=rec_en,
        )
    return CheckResult(
        "true_peak", "warning", value, limit,
        message_de=(
            f"Deine lautesten Stellen sind sehr nah am Maximum. Wenn {platform} deine Datei "
            "umwandelt (in MP3 oder AAC), können sie verzerren."
        ),
        message_en=(
            f"Your loudest moments are very close to the maximum. When {platform} converts "
            "your file (to MP3 or AAC), they can distort."
        ),
        recommendation_de=rec_de,
        recommendation_en=rec_en,
    )


def check_mono(measurement: Measurement) -> CheckResult | None:
    """Hint for mono files. Returns None for stereo or unknown channel count.

    Loudness is measured per ITU-R BS.1770, as the platforms do. A mono file is
    played on both speakers, so it sounds slightly louder than a stereo file with
    the same reading. That is worth knowing, not a fault.
    """
    if measurement.channels != 1:
        return None
    return CheckResult(
        "mono", "ok", 1.0, 1.0,
        message_de=(
            "Deine Folge ist mono (ein Kanal). Für Sprache ist das völlig in Ordnung. Gemessen wird "
            "so, wie die Plattformen messen. Über zwei Lautsprecher oder Kopfhörer kann eine Mono-Datei "
            "etwas lauter wirken als eine Stereo-Datei mit demselben Messwert."
        ),
        message_en=(
            "Your episode is mono (one channel). That is perfectly fine for speech. It is measured the "
            "way the platforms measure. On two speakers or headphones a mono file can sound a little "
            "louder than a stereo file with the same reading."
        ),
        recommendation_de="Hier ist nichts zu tun.",
        recommendation_en="Nothing to do here.",
    )


def build_report(measurement: Measurement, target: Target) -> Report:
    """All loudness checks for one platform."""
    checks = [check_loudness(measurement, target), check_true_peak(measurement, target)]
    mono = check_mono(measurement)
    if mono is not None:
        checks.append(mono)
    return Report(target=target, measurement=measurement, checks=checks)
