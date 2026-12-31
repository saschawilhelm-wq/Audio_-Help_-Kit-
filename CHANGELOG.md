# Changelog

All notable changes to Audio Help Kit. Format based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), versions follow [Semantic Versioning](https://semver.org/).

## [0.1.0] - not released yet

First public release.

### Added

- `audio-help-kit check FILE --platform NAME`: measures loudness, true peak and loudness range (ffmpeg `ebur128`, ITU-R BS.1770) and reports in plain language with a traffic light: too quiet, too loud, fine, and peaks over the limit.
- `--platform all`: check one file against every platform at once.
- Checks of the recording itself, shown once per file as "Sound of the recording": background noise (judged against the voice), level differences between passages, clipping, dropouts and long gaps, with the times where to listen. Limits: in MP3 and AAC files most clipping and dropouts can't be detected, and the report says so; quiet passages are named, but not who is speaking.
- `audio-help-kit fix FILE --platform NAME`: writes `<name>_normalized.<ext>` next to the original. Exact gain to the target; a true peak limiter (4x oversampled) only when the peaks would go over the limit. The result is measured again and shown before/after. The original file is never modified.
- `fix` keeps the input format: WAV, MP3, M4A/AAC and FLAC stay what they are, with the same sample rate, channels and bit rate, plus tags and cover art.
- `audio-help-kit app`: a simple interface in the browser, designed in Figma. Drop an episode, pick a platform, read the traffic-light report, click "Fix", save the corrected file. German and English, light and dark mode. Runs on 127.0.0.1 only, uses no external fonts or scripts, and the file never leaves the computer.
- In the app the corrected file is offered as a download (to the Downloads folder), because a browser does not know which folder a dropped file came from. The command line keeps writing it next to the original.
- Platform targets in `targets/platforms.yaml` with source and date: Spotify (-14 LUFS, -1 dBTP, -2 dBTP for files louder than -14) and Apple Podcasts (-16 LUFS ±1, -1 dBTP) from official pages; YouTube, Amazon Music and Deezer at -16 LUFS / -1 dBTP as the maintainer's choice, since none of them publishes an official figure.
- German (default) and English output, `--lang en`.
- Note for mono episodes (measured per BS.1770, as the platforms do).
- Clear message with install hints if ffmpeg is missing.
- `--version`, and `python -m audio_help_kit` as a fallback when the command is not on the PATH.
- Installation guide in three steps and FAQ, both in English and German. Issue forms for bug reports and feedback.

[0.1.0]: https://github.com/saschawilhelm-wq/Audio_-Help_-Kit-/releases/tag/v0.1.0
