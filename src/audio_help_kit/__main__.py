"""Allow `python -m audio_help_kit ...` when the audio-help-kit command is not on the PATH."""

from .cli import app

app(prog_name="audio-help-kit")
