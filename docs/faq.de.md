# Häufige Fragen

*English version: [faq.md](faq.md)*

## 1. Wird meine Audiodatei irgendwo hochgeladen?

Nein. Audio Help Kit läuft komplett auf deinem Computer. Deine Folge verlässt ihn nie, nichts wird an einen Server geschickt, und es gibt kein Tracking. Nach der Installation funktioniert es auch ohne Internet.

## 2. Was bedeuten „Lautheit“, „LUFS“ und „Spitzen“?

**Lautheit** ist, wie laut deine ganze Folge im Schnitt klingt, gemessen so, wie das menschliche Gehör funktioniert. Die Einheit heißt **LUFS**. Je näher an null, desto lauter: -14 LUFS ist lauter als -16 LUFS. Ein Schritt (1 LU) entspricht 1 dB an deinem Regler.

Plattformen und Podcast-Apps gleichen die Lautstärke von Folgen an, damit Hörerinnen und Hörer nicht bei jeder Sendung nachregeln müssen. Ist deine Folge deutlich leiser als das Ziel der Plattform, klingt sie neben anderen Podcasts schwächer. Ist sie deutlich lauter, wird sie leiser gedreht, und die Mühe, sie laut zu machen, war umsonst.

**Spitzen** sind die lautesten kurzen Momente: ein Lachen, ein „P“, das ins Mikro ploppt, eine Tür. Kommen sie zu nah an das Maximum, das eine Datei abbilden kann, können sie verzerren, wenn die Plattform deine Datei in ihr eigenes Format umwandelt. Deshalb hat jede Plattform eine Grenze für Spitzen, z. B. -1 dB.

Merken musst du dir davon nichts. Der Bericht sagt dir in normalen Worten, was du ändern solltest.

## 3. Ich veröffentliche über meinen Podcast-Hoster überall. Welche Plattform wähle ich?

Die meisten Hoster schicken dieselbe Datei an alle Plattformen, du brauchst also eine Datei, die überall passt. Unsere Empfehlung: **`--platform apple_podcasts`**, also -16 LUFS mit Spitzen höchstens bei -1 dB. Das ist Apples offizielle Empfehlung und der übliche Podcast-Standard. Audio Help Kit nimmt dieselben Werte für YouTube, Amazon Music und Deezer.

Der einzige Unterschied ist Spotify mit -14 LUFS. Spotify macht leisere Dateien lauter, aber nur so weit, wie ihre Spitzen es erlauben. Eine Datei mit -16 kann dort also bis zu etwa 2 dB leiser laufen. Wenn die meisten deiner Hörerinnen und Hörer Spotify nutzen, nimm stattdessen `--platform spotify`. Auf Apple ist die Datei dann etwas lauter als empfohlen.

So siehst du auf einen Blick, wie eine Datei überall abschneidet:

```
audio-help-kit check folge.mp3 --platform all
```

## 4. Verändert `fix` den Klang meiner Folge? Ist mein Original sicher?

Dein Original wird nie verändert. `fix` schreibt immer eine neue Datei daneben, mit `_normalized` im Namen (z. B. `folge_normalized.mp3`). In der App (`audio-help-kit app`) speicherst du diese neue Datei mit einem Klick, sie landet in deinem Download-Ordner.

`fix` macht die ganze Folge gleichmäßig lauter oder leiser, wie wenn du einen einzigen Regler bewegst. Es komprimiert nicht, es entzerrt nicht, es „mastert“ nichts. Nur wenn das Lauterdrehen die lautesten Momente über die Spitzen-Grenze der Plattform heben würde, fängt ein Limiter diese kurzen Spitzen ab. Die Ausgabe sagt dir, wenn das passiert ist.

Gut zu wissen: Wenn eine Folge sehr leise ist, wird beim Lauterdrehen auch das Hintergrundrauschen lauter. Dann lohnt es sich, beim nächsten Mal mit etwas mehr Pegel aufzunehmen.

## 5. Welche Datei prüfe ich: meinen WAV-Export oder die MP3, die ich hochlade?

**Prüf die Datei, die du hochlädst.** Die bekommen deine Hörerinnen und Hörer.

**Korrigier die unkomprimierte Datei, wenn du sie hast** (WAV, AIFF, FLAC): `fix` auf die WAV anwenden, aus der `_normalized`-WAV deine MP3 machen und diese MP3 noch einmal prüfen, denn die Umwandlung in MP3 kann die Spitzen ein wenig anheben. Auch Übersteuerung und Aussetzer findest du besser in der WAV, in einer MP3 hinterlassen sie kaum Spuren.

Wenn du nur die MP3 hast, funktioniert `fix` auch damit. Die Datei wird dann noch einmal kodiert, das kostet ein klein wenig Qualität, und die Ausgabe weist dich darauf hin.

---

Noch eine Frage? [Stell sie hier](https://github.com/saschawilhelm-wq/Audio_-Help_-Kit-/issues/new/choose).
