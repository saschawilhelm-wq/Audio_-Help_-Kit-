# Audio Help Kit installieren

*English version: [install.md](install.md)*

Drei Schritte. Du tippst ein paar Befehle in ein Terminal-Fenster, mehr braucht es nicht. Wähle dein System:

- [Windows](#windows)
- [macOS](#macos)
- [Linux](#linux)

Audio Help Kit braucht zwei Dinge auf deinem Computer: **Python** (die Sprache, in der es geschrieben ist) und **ffmpeg** (ein kostenloses Programm, das Audiodateien liest). Beide sind kostenlos und weit verbreitet.

## Windows

Öffne **Terminal** (oder **PowerShell**) über das Startmenü.

**Schritt 1: Python.** Lade Python 3.11 oder neuer von [python.org/downloads](https://www.python.org/downloads/) herunter und starte den Installer. Setz im ersten Fenster **den Haken bei „Add python.exe to PATH“** und klick dann auf „Install Now“.

**Schritt 2: ffmpeg.** Tippe im Terminal:

```
winget install ffmpeg
```

Dann **das Terminal schließen und ein neues öffnen**, damit es die neuen Programme findet.

**Schritt 3: Audio Help Kit.**

```
py -m pip install https://github.com/saschawilhelm-wq/Audio_-Help_-Kit-/archive/refs/tags/v0.1.0.zip
```

## macOS

Öffne das **Terminal** (Programme → Dienstprogramme → Terminal).

**Schritt 1: Homebrew.** Homebrew installiert Programme über das Terminal. Kopier den Installationsbefehl von [brew.sh](https://brew.sh), füge ihn ins Terminal ein und folge den Anweisungen. Wenn du Homebrew schon hast, überspring diesen Schritt.

**Schritt 2: ffmpeg und pipx.** pipx installiert Kommandozeilen-Programme so, dass sie nichts anderes stören.

```
brew install ffmpeg pipx
pipx ensurepath
```

Dann **das Terminal schließen und ein neues öffnen**.

**Schritt 3: Audio Help Kit.**

```
pipx install https://github.com/saschawilhelm-wq/Audio_-Help_-Kit-/archive/refs/tags/v0.1.0.zip
```

## Linux

Für Ubuntu 24.04 oder neuer und Debian 12 oder neuer. Ältere Versionen bringen ein zu altes Python mit (Audio Help Kit braucht 3.11+).

**Schritt 1: ffmpeg und pipx.**

```
sudo apt install ffmpeg pipx
```

**Schritt 2: pipx-Programme verfügbar machen.**

```
pipx ensurepath
```

Dann **das Terminal schließen und ein neues öffnen**.

**Schritt 3: Audio Help Kit.**

```
pipx install https://github.com/saschawilhelm-wq/Audio_-Help_-Kit-/archive/refs/tags/v0.1.0.zip
```

## Hat es geklappt?

```
audio-help-kit --version
```

sollte `audio-help-kit 0.1.0` anzeigen. Jetzt deine erste Folge prüfen:

```
audio-help-kit check folge.mp3 --platform spotify
```

Tipp: Statt den Dateinamen zu tippen, schreib `audio-help-kit check ` (mit Leerzeichen am Ende) und zieh die Audiodatei aus dem Dateimanager ins Terminal-Fenster. Der Pfad wird dann automatisch eingefügt.

Die Ausgabe ist standardmäßig auf Deutsch, mit `--lang en` auf Englisch. Beispiele stehen in den [FAQ](faq.de.md) und in der [README](../README.md#examples).

Lieber klicken statt tippen? Starte die App, sie öffnet sich im Browser:

```
audio-help-kit app
```

Dort ziehst du deine Folge hinein, liest den Bericht und klickst auf „Korrigieren“. Die korrigierte Datei landet in deinem Download-Ordner. Zum Beenden drückst du im Terminal Strg+C.

## Wenn etwas nicht klappt

**„audio-help-kit“ wird nicht erkannt / command not found**
Terminal schließen und ein neues öffnen. Wenn es dann immer noch nicht geht:
- Windows: nimm `py -m audio_help_kit` statt `audio-help-kit`, z. B. `py -m audio_help_kit check folge.mp3`.
- macOS/Linux: `pipx ensurepath` noch einmal ausführen und ein neues Terminal öffnen.

**Das Programm meldet, dass ffmpeg fehlt**
Schritt 2 ist nicht fertig geworden, oder das Terminal war schon offen, bevor er fertig war. Öffne ein neues Terminal und tippe `ffmpeg -version`. Wenn auch das nicht geht, wiederhole Schritt 2.

**„externally-managed-environment“ auf macOS oder Linux**
Du hast `pip install` statt `pipx install` benutzt. Nimm den pipx-Befehl aus Schritt 3.

**Etwas anderes**
[Melde es hier](https://github.com/saschawilhelm-wq/Audio_-Help_-Kit-/issues/new/choose) und füge ein, was im Terminal steht.

## Aktualisieren und entfernen

Wenn es eine neue Version gibt, führe den Befehl aus Schritt 3 mit der neuen Versionsnummer im Link erneut aus, und zwar so:
- Windows: `py -m pip install --upgrade <Link>`
- macOS/Linux: `pipx install --force <Link>`

Audio Help Kit entfernen:
- Windows: `py -m pip uninstall audio_help_kit`
- macOS/Linux: `pipx uninstall audio_help_kit`
