# Audio Help Kit

Open-source loudness check and normalization tool for independent podcasters.

*Auf Deutsch: [Installation](docs/install.de.md) · [Häufige Fragen](docs/faq.de.md). Das Programm selbst spricht standardmäßig Deutsch.*

Most indie podcasts don't fail on content, they fail on sound: wrong loudness, levels that jump between episodes, files that sound off on Spotify, Apple Podcasts or YouTube. Hiring an audio engineer for every episode isn't realistic for most of them. Audio Help Kit lets podcasters check and fix the basics themselves.

## What it does

- Measures integrated loudness (LUFS), true peak and loudness range of a finished episode
- Explains in plain language what's wrong and what to do about it
- Normalizes the file to the target of the platform you publish on, if you want it to
- Never touches your original file; corrected audio is written as a new file
- Runs entirely on your computer: no upload, no account, no tracking

## Install

Three steps: Python, ffmpeg, Audio Help Kit. Step-by-step for Windows, macOS and Linux: **[docs/install.md](docs/install.md)** (Deutsch: [docs/install.de.md](docs/install.de.md)).

## The app

Prefer clicking to typing? Start the app:

```
audio-help-kit app
```

It opens in your browser: drop your episode, pick the platform, read the report, click "Fix", save the corrected file. It runs only on your computer and your file never leaves it. German by default, switch to English at the top right. To stop it, press Ctrl+C in the terminal.

Because a browser doesn't know which folder a file came from, the app saves the corrected file to your Downloads folder instead of next to the original. The command line (`fix`, below) puts it next to the original.

## Examples

Output is German by default; add `--lang en` for English.

### Check an episode

```
$ audio-help-kit check episode-12.mp3 --platform spotify --lang en
episode-12.mp3
Measured: loudness -23.1 LUFS, highest peak -11.0 dBTP, variation 4.9 LU

Spotify  ● Problem
  Loudness: Your episode is quieter than Spotify recommends. Listeners have to turn up the volume, and it sounds weaker next to other podcasts.
    → Raise the level by about 9 dB.
  Peaks: Your loudest moments stay below the limit, nothing will distort.
    → Nothing to do here.
```

### Check against every platform at once

```
$ audio-help-kit check episode-12.mp3 --platform all --lang en
...
Apple Podcasts  ● Problem
  Loudness: Your episode is quieter than Apple Podcasts recommends. Listeners have to turn up the volume, and it sounds weaker next to other podcasts.
    → Raise the level by about 7 dB.
  Peaks: Your loudest moments stay below the limit, nothing will distort.
    → Nothing to do here.

YouTube  ● Problem
...
  Note: YouTube publishes no official target. The value is a recommendation by Audio Help Kit.
...
```

### Fix it

```
$ audio-help-kit fix episode-12.mp3 --platform apple_podcasts --lang en
episode-12.mp3

Before (Apple Podcasts)  ● Problem
  Measured: loudness -23.1 LUFS, highest peak -11.0 dBTP, variation 4.9 LU
  Loudness: Your episode is quieter than Apple Podcasts recommends. Listeners have to turn up the volume, and it sounds weaker next to other podcasts.
    → Raise the level by about 7 dB.
  Peaks: Your loudest moments stay below the limit, nothing will distort.
    → Nothing to do here.

After (Apple Podcasts)  ● OK
  Measured: loudness -16.0 LUFS, highest peak -3.3 dBTP, variation 4.9 LU
  Loudness: The loudness of your episode is right for Apple Podcasts.
    → Nothing to do here.
  Peaks: Your loudest moments stay below the limit, nothing will distort.
    → Nothing to do here.

Level changed by +7.8 dB.
The file had to be encoded again for this. With MP3 or AAC that costs a tiny bit of quality. If you still have the uncompressed version (e.g. WAV), normalize that instead.
New file saved: ~/Podcast/episode-12_normalized.mp3
Your original file was not changed.
```

### Auf Deutsch (Standard)

```
$ audio-help-kit check folge-12.mp3
folge-12.mp3
Gemessen: Lautheit -23,1 LUFS, höchste Spitze -11,0 dBTP, Schwankung 4,9 LU

Spotify  ● Problem
  Lautstärke: Deine Folge ist leiser, als Spotify empfiehlt. Deine Hörerinnen und Hörer müssen lauter drehen, und neben anderen Podcasts klingt sie schwächer.
    → Mach sie um etwa 9 dB lauter.
  Spitzen: Deine lautesten Stellen bleiben unter der Grenze, da verzerrt nichts.
    → Hier ist nichts zu tun.
```

### Platforms

| `--platform` | Target | Peak limit | Source |
|---|---|---|---|
| `spotify` (default) | -14 LUFS | -1 dBTP (-2 dBTP if louder than -14) | official |
| `apple_podcasts` | -16 LUFS ±1 | -1 dBTP | official |
| `youtube` | -16 LUFS | -1 dBTP | no official figure, maintainer's choice |
| `amazon_music` | -16 LUFS | -1 dBTP | no official figure, maintainer's choice |
| `deezer` | -16 LUFS | -1 dBTP | no official figure, maintainer's choice |
| `all` (check only) | | | |

Sources and dates are in [`targets/platforms.yaml`](targets/platforms.yaml). Not sure which to pick? See the [FAQ](docs/faq.md#3-i-publish-everywhere-through-my-podcast-host-which-platform-do-i-pick).

## FAQ

The five questions podcasters ask first: [docs/faq.md](docs/faq.md) (Deutsch: [docs/faq.de.md](docs/faq.de.md)).

## Status

Version 0.1: loudness check and correction on the command line. Next up: noise floor, level differences between speakers, clipping and dropouts. See [ROADMAP.md](ROADMAP.md) and [CHANGELOG.md](CHANGELOG.md).

## Who is behind this

Built by Sascha Wilhelm, audio engineer and member of Podcast Allianz e.V. (Leipzig), a non-profit supporting independent podcasters. The first users and testers are the podcasts supported through the association.

## Feedback and contributing

Found a bug, or a message that confused you? [Open an issue](https://github.com/saschawilhelm-wq/Audio_-Help_-Kit-/issues/new/choose), in German or English. Developers: see [CONTRIBUTING.md](CONTRIBUTING.md). The platform target table (`targets/platforms.yaml`) is a good place to start: targets change, and keeping them current is useful to everyone.

## License

MIT, see [LICENSE](LICENSE).
