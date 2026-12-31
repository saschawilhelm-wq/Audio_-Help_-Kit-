"""Turn an analysis of the recording into plain-language findings (German and English).

These findings are about the file itself, not about a platform. They use the same
CheckResult as the loudness report: finding, explanation, recommendation.
"""

from __future__ import annotations

from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .analyze import Analysis, analyze
from .measure import Measurement, measure
from .report import CheckResult, Status

NOISE_OK_DB = 35.0
"""Background at least this far below the voice: not noticeable. Decent recordings reach 35 to 50 dB."""
NOISE_PROBLEM_DB = 25.0
NOISE_UNCLEAR_DB = 10.0
"""Below this there are practically no quiet moments, so noise can't be told from music or talking."""
LEVEL_WARNING_DB = 6.0
LEVEL_PROBLEM_DB = 10.0
CLIPPING_PROBLEM_PLACES = 5
DROPOUT_PROBLEM_PLACES = 5
SILENCE_PROBLEM_S = 30.0
MAX_TIMES = 5

_NOTHING_DE = "Hier ist nichts zu tun."
_NOTHING_EN = "Nothing to do here."
_LOSSY_DE = "In MP3- und AAC-Dateien ist das nur teilweise zu erkennen. Sicherer ist es, die WAV-Fassung zu prüfen."
_LOSSY_EN = "In MP3 and AAC files this can only be detected in part. Checking the WAV version is safer."


def clock(seconds: float) -> str:
    """75 -> 1:15, 3675 -> 1:01:15, as podcast players show it."""
    minutes, secs = divmod(int(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours}:{minutes:02d}:{secs:02d}" if hours else f"{minutes}:{secs:02d}"


def _times(times: Iterable[float], lang: str) -> str:
    labels = list(dict.fromkeys(clock(t) for t in times))
    text = ", ".join(labels[:MAX_TIMES])
    if len(labels) > MAX_TIMES:
        text += f" und {len(labels) - MAX_TIMES} weitere" if lang == "de" else f" and {len(labels) - MAX_TIMES} more"
    return text


def check_noise(a: Analysis) -> CheckResult:
    """Is the background quiet enough compared to the voice?

    Compared to the voice and not to a fixed level, because noise is raised together
    with the voice when a quiet recording is brought to the platform's loudness.
    """
    value = a.noise_distance
    if value < NOISE_UNCLEAR_DB:
        return CheckResult(
            "noise", "warning", value, NOISE_OK_DB,
            message_de=(
                "In deiner Folge gibt es kaum ruhige Momente, deshalb lässt sich das Hintergrundgeräusch "
                "nicht beurteilen. Entweder läuft durchgehend Musik, oder der Hintergrund ist fast so laut wie die Stimme."
            ),
            message_en=(
                "Your episode has hardly any quiet moments, so the background noise can't be judged. Either "
                "music runs all the way through, or the background is almost as loud as the voice."
            ),
            recommendation_de="Hör in eine Sprechpause hinein. Wenn es dort rauscht oder brummt, geh näher ans Mikrofon und such dir einen ruhigeren Raum.",
            recommendation_en="Listen to a pause between sentences. If you hear hiss or hum there, move closer to the microphone and find a quieter room.",
        )
    if value >= NOISE_OK_DB:
        return CheckResult(
            "noise", "ok", value, NOISE_OK_DB,
            message_de="Der Hintergrund ist leise genug. In den Sprechpausen stört nichts.",
            message_en="The background is quiet enough. Nothing gets in the way between sentences.",
            recommendation_de=_NOTHING_DE,
            recommendation_en=_NOTHING_EN,
        )
    tips_de = (
        "Am meisten hilft es, näher ans Mikrofon zu gehen (etwa eine Handbreit). Schalte Lüfter, Klimaanlage und "
        "Kühlschrank aus und nimm in einem Raum mit Teppich, Vorhängen oder Sofa auf. Rauscht es auch in einem stillen "
        "Raum, ist oft die Aufnahme zu leise eingestellt und wurde später hochgezogen. Läuft unter der Stimme "
        "absichtlich Musik, kannst du diesen Hinweis ignorieren."
    )
    tips_en = (
        "What helps most is moving closer to the microphone (about a hand's width). Turn off fans, air conditioning and "
        "the fridge, and record in a room with carpet, curtains or a sofa. If it hisses even in a silent room, the "
        "recording level was often set too low and raised later. If music runs under the voice on purpose, you can "
        "ignore this."
    )
    if value >= NOISE_PROBLEM_DB:
        return CheckResult(
            "noise", "warning", value, NOISE_OK_DB,
            message_de="Zwischen den Sätzen ist der Hintergrund zu hören, zum Beispiel Rauschen, Brummen oder Raumhall. Mit Kopfhörern fällt das auf.",
            message_en="Between sentences the background can be heard, for example hiss, hum or room echo. It is noticeable on headphones.",
            recommendation_de=tips_de,
            recommendation_en=tips_en,
        )
    return CheckResult(
        "noise", "problem", value, NOISE_OK_DB,
        message_de="Der Hintergrund ist deutlich zu hören und lenkt von der Stimme ab. Wenn die Folge lauter gemacht wird, wird auch er lauter.",
        message_en="The background is clearly audible and distracts from the voice. If the episode is made louder, it gets louder too.",
        recommendation_de=tips_de,
        recommendation_en=tips_en,
    )


def check_clipping(a: Analysis) -> CheckResult:
    """Was the recording or the export driven over the maximum?"""
    n = len(a.clipping)
    if n == 0:
        return CheckResult(
            "clipping", "ok", 0.0, 0.0,
            message_de="Keine übersteuerten Stellen gefunden.",
            message_en="No clipped places found.",
            recommendation_de=_LOSSY_DE if a.lossy else _NOTHING_DE,
            recommendation_en=_LOSSY_EN if a.lossy else _NOTHING_EN,
        )
    status: Status = "problem" if n >= CLIPPING_PROBLEM_PLACES else "warning"
    return CheckResult(
        "clipping", status, float(n), 0.0,
        message_de=f"Hier ist der Ton übersteuert: {_times(a.clipping, 'de')}. Dort war das Signal zu laut und wurde abgeschnitten, das klingt kratzig.",
        message_en=f"The sound is clipped here: {_times(a.clipping, 'en')}. The signal was too loud and got cut off, which sounds harsh.",
        recommendation_de=(
            "Leiser machen repariert das nicht. Prüf zuerst, ob die Originalaufnahme an diesen Stellen sauber ist, dann "
            "reicht ein neuer Export mit weniger Lautstärke. Sonst stell beim nächsten Mal den Aufnahmepegel niedriger ein, "
            "sodass auch Lachen nicht in den roten Bereich geht."
        ),
        recommendation_en=(
            "Turning it down doesn't repair this. First check whether the original recording is clean at these places, then "
            "a new export at a lower level is enough. Otherwise set the recording level lower next time, so that even "
            "laughter stays out of the red."
        ),
    )


def check_levels(a: Analysis) -> CheckResult | None:
    """Are all passages about equally loud? None if there is too little speech to tell.

    Who is speaking can't be recognized without AI, so this names the quiet passages and
    leaves it to the podcaster to see whether they belong to one person.
    """
    if a.level_spread is None:
        return None
    value = a.level_spread
    if value < LEVEL_WARNING_DB:
        return CheckResult(
            "levels", "ok", value, LEVEL_WARNING_DB,
            message_de="Alle Passagen sind ungefähr gleich laut.",
            message_en="All passages are about equally loud.",
            recommendation_de=_NOTHING_DE,
            recommendation_en=_NOTHING_EN,
        )
    longest = sorted(a.quiet_passages, key=lambda s: s.length, reverse=True)[:MAX_TIMES]
    starts = sorted(s.start for s in longest)
    n = round(value)
    return CheckResult(
        "levels", "problem" if value >= LEVEL_PROBLEM_DB else "warning", value, LEVEL_WARNING_DB,
        message_de=(
            f"Manche Passagen sind etwa {n} dB leiser als andere, zum Beispiel ab {_times(starts, 'de')}. "
            "Wer zuhört, muss dort lauter und danach wieder leiser drehen."
        ),
        message_en=(
            f"Some passages are about {n} dB quieter than others, for example from {_times(starts, 'en')}. "
            "Listeners have to turn the volume up there and down again afterwards."
        ),
        recommendation_de=(
            "Hör in diese Stellen hinein. Ist es immer dieselbe Person, mach ihre Spur lauter, bevor du die Folge "
            "exportierst. Wechselt es bei einer Person, hat sie sich wahrscheinlich vom Mikrofon wegbewegt."
        ),
        recommendation_en=(
            "Listen to these places. If it is always the same person, raise their track before you export the episode. "
            "If one person's level changes, they probably moved away from the microphone."
        ),
    )


def check_silence(a: Analysis) -> CheckResult:
    """Are there long gaps nobody planned?"""
    longest = max((s.length for s in a.silences), default=0.0)
    if not a.silences:
        return CheckResult(
            "silence", "ok", 0.0, 0.0,
            message_de="Keine langen Lücken gefunden.",
            message_en="No long gaps found.",
            recommendation_de=_NOTHING_DE,
            recommendation_en=_NOTHING_EN,
        )
    starts = [s.start for s in a.silences]
    return CheckResult(
        "silence", "problem" if longest >= SILENCE_PROBLEM_S else "warning", longest, 0.0,
        message_de=f"Hier ist länger nichts zu hören: {_times(starts, 'de')}. Die längste Lücke dauert {round(longest)} Sekunden. Viele denken dann, die Folge sei zu Ende.",
        message_en=f"Nothing can be heard for a while here: {_times(starts, 'en')}. The longest gap lasts {round(longest)} seconds. Many listeners will think the episode is over.",
        recommendation_de="Schneide die Lücken heraus, falls sie keine Absicht sind. Am Ende der Datei ist oft nur der Export zu lang eingestellt.",
        recommendation_en="Cut the gaps out unless they are intended. At the end of the file the export range is often just set too long.",
    )


def check_dropouts(a: Analysis) -> CheckResult:
    """Does the sound break off for a moment in the middle of a word?"""
    n = len(a.dropouts)
    if n == 0:
        return CheckResult(
            "dropouts", "ok", 0.0, 0.0,
            message_de="Keine Aussetzer gefunden.",
            message_en="No dropouts found.",
            recommendation_de=_LOSSY_DE if a.lossy else _NOTHING_DE,
            recommendation_en=_LOSSY_EN if a.lossy else _NOTHING_EN,
        )
    return CheckResult(
        "dropouts", "problem" if n >= DROPOUT_PROBLEM_PLACES else "warning", float(n), 0.0,
        message_de=f"Hier bricht der Ton mitten im Sprechen kurz ab: {_times(a.dropouts, 'de')}.",
        message_en=f"The sound briefly breaks off in the middle of speaking here: {_times(a.dropouts, 'en')}.",
        recommendation_de=(
            "Prüf, ob die Aussetzer schon in der Originalaufnahme sind. Bei Online-Gesprächen liegt es meist an der "
            "Internetverbindung: Lass alle ihre eigene Spur lokal aufnehmen. Bei Aufnahmen am Computer helfen ein anderes "
            "USB-Kabel und weniger offene Programme."
        ),
        recommendation_en=(
            "Check whether the dropouts are already in the original recording. In online calls the internet connection is "
            "usually the cause: have everyone record their own track locally. When recording on a computer, another USB "
            "cable and fewer open programs help."
        ),
    )


def check_quality(a: Analysis) -> list[CheckResult]:
    """All findings about the recording, in the order they are shown."""
    checks = [check_noise(a), check_levels(a), check_clipping(a), check_dropouts(a), check_silence(a)]
    return [c for c in checks if c is not None]


def examine(path: str | Path) -> tuple[Measurement, list[CheckResult]]:
    """Loudness and recording checks of one file, side by side: each reads the whole file once."""
    with ThreadPoolExecutor(2) as pool:
        loudness, recording = pool.submit(measure, path), pool.submit(analyze, path)
        return loudness.result(), check_quality(recording.result())
