# Contributing to Audio Help Kit

Thanks for helping. This tool is for podcasters, not engineers, so clear wording matters as much as correct code.

## Easiest way to help: platform targets

`targets/platforms.yaml` lists the loudness target for each platform. Targets change and some are not officially published. If you find an official source:

1. Update `lufs`, `true_peak`, `source_url` and `checked_on`.
2. Set `verified: true` only if the numbers are on an official page of the platform.
3. Say in `note` what the source says.

## Development setup

You need Python 3.11+ and [ffmpeg](https://ffmpeg.org/download.html).

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest
```

## Rules for code

- Small modules: `measure.py`, `targets.py`, `report.py`, `normalize.py`, `cli.py`.
- Every check returns a structured result with `status`, `value`, `target`, and messages and recommendations in German and English.
- Write messages for a podcaster: "your episode is too quiet for Spotify, raise it by about 4 dB", not "-18.2 LUFS below target".
- Never modify the input file. Output goes to a new file with the suffix `_normalized`.
- Everything runs locally. No cloud calls, no telemetry.
- Every check gets a test with a synthetic signal (generated with numpy), not real audio.
- Ask in an issue before adding a dependency.

## Pull requests

Keep them small and describe what changed and why. For anything beyond the roadmap, open an issue first.
