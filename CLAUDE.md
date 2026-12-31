# Audio Help Kit: project instructions for Claude Code

## What this is

Open-source loudness check and normalization tool for independent podcasters. MIT license. Maintainer: Sascha Wilhelm, audio engineer. Users are podcasters, not engineers: every output must be understandable without knowing what LUFS means.

Read README.md and ROADMAP.md before starting any task. Work phase by phase, don't jump ahead.

## Tech decisions (fixed unless the maintainer changes them)

- Python 3.11+, package managed with `pyproject.toml`
- Loudness measurement via ffmpeg's `ebur128` filter (ffmpeg must be installed; check at startup and give a clear error with install hint if missing)
- Fallback for measurement if needed: `pyloudnorm`
- `PyYAML` to read `targets/platforms.yaml`
- `numpy` for the recording checks in `analyze.py` (comes with `pyloudnorm` anyway)
- CLI first with `typer`. The GUI is a local browser app (`webapp.py` + `web/`, stdlib server on 127.0.0.1, no external assets), designed in the Figma file "Audio Help Kit – App"
- Platform targets live in `targets/platforms.yaml`, never hardcoded. Each entry has `lufs`, `true_peak`, `source_url`, `checked_on`
- Output files are always new files next to the original, suffix `_normalized`. Never overwrite or modify the input
  - Exception (maintainer decision): the browser app (`audio-help-kit app`, `webapp.py`) can't know a dropped file's folder, so it works on a temporary copy and offers the `_normalized` file as a download. The input is still never modified
- Tests with `pytest`. Every check gets at least one test with a synthetic signal (generate with numpy, don't rely on real audio in tests)

## Code rules

- Small modules: `measure.py`, `report.py`, `normalize.py`, `targets.py`, `cli.py`, `webapp.py`, `analyze.py` (numbers about the recording), `quality.py` (their wording)
- Every check returns a structured result: `status` (ok / warning / problem), `value`, `target`, `message_de`, `message_en`, `recommendation_de`, `recommendation_en`
- Messages are written for a podcaster. Say "your episode is too quiet for Spotify, raise the level by about 4 dB" not "integrated loudness -18.2 LUFS below target -14 LUFS"
- German and English from the start, English is the code language, user-facing strings in both
- No cloud calls, no telemetry, everything runs locally
- Keep dependencies minimal. Ask before adding one that isn't in the list above

## Working style

- Before writing code for a phase, list the files you will create and what each does. Short, then build
- Commit in small steps with clear messages
- When something in the roadmap is unclear or seems wrong from an audio engineering point of view, say so and ask. The maintainer knows audio better than the roadmap does
- Don't add features that aren't in the roadmap without asking
