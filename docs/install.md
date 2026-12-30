# Installing Audio Help Kit

*Deutsche Fassung: [install.de.md](install.de.md)*

Three steps. You type a few commands into a terminal window; nothing else is needed. Pick your system:

- [Windows](#windows)
- [macOS](#macos)
- [Linux](#linux)

Audio Help Kit needs two things on your computer: **Python** (the language it is written in) and **ffmpeg** (a free program that reads audio files). Both are free and widely used.

## Windows

Open **Terminal** (or **PowerShell**) from the Start menu.

**Step 1: Python.** Download Python 3.11 or newer from [python.org/downloads](https://www.python.org/downloads/) and run the installer. On the first screen, **tick "Add python.exe to PATH"**, then click "Install Now".

**Step 2: ffmpeg.** In the terminal, type:

```
winget install ffmpeg
```

Then **close the terminal and open a new one**, so it finds the new programs.

**Step 3: Audio Help Kit.**

```
py -m pip install https://github.com/saschawilhelm-wq/Audio_-Help_-Kit-/archive/refs/tags/v0.1.0.zip
```

## macOS

Open **Terminal** (Programs → Utilities → Terminal).

**Step 1: Homebrew.** Homebrew installs programs from the terminal. Copy the install command from [brew.sh](https://brew.sh), paste it into the terminal and follow the instructions. Skip this if you already have Homebrew.

**Step 2: ffmpeg and pipx.** pipx installs command line tools so they don't get in the way of anything else.

```
brew install ffmpeg pipx
pipx ensurepath
```

Then **close the terminal and open a new one**.

**Step 3: Audio Help Kit.**

```
pipx install https://github.com/saschawilhelm-wq/Audio_-Help_-Kit-/archive/refs/tags/v0.1.0.zip
```

## Linux

For Ubuntu 24.04 or newer and Debian 12 or newer. Older versions ship a Python that is too old (Audio Help Kit needs 3.11+).

**Step 1: ffmpeg and pipx.**

```
sudo apt install ffmpeg pipx
```

**Step 2: Make pipx tools available.**

```
pipx ensurepath
```

Then **close the terminal and open a new one**.

**Step 3: Audio Help Kit.**

```
pipx install https://github.com/saschawilhelm-wq/Audio_-Help_-Kit-/archive/refs/tags/v0.1.0.zip
```

## Did it work?

```
audio-help-kit --version
```

should print `audio-help-kit 0.1.0`. Now check your first episode:

```
audio-help-kit check episode.mp3 --platform spotify
```

Tip: instead of typing the file name, type `audio-help-kit check ` (with a space at the end) and drag the audio file from your file manager into the terminal window. The path is filled in for you.

The output is German by default. Add `--lang en` for English. See the [examples in the README](../README.md#examples).

Prefer clicking? Start the app, which opens in your browser:

```
audio-help-kit app
```

Drop your episode there, read the report and click "Fix". The corrected file goes to your Downloads folder. To stop the app, press Ctrl+C in the terminal.

## If something goes wrong

**"audio-help-kit" is not recognized / command not found**
Close the terminal and open a new one. If it still doesn't work:
- Windows: use `py -m audio_help_kit` instead of `audio-help-kit`, e.g. `py -m audio_help_kit check episode.mp3`.
- macOS/Linux: run `pipx ensurepath` again and open a new terminal.

**The tool says ffmpeg was not found**
Step 2 did not finish, or the terminal was opened before it finished. Open a new terminal and type `ffmpeg -version`. If that also fails, repeat step 2.

**"externally-managed-environment" on macOS or Linux**
You used `pip install` instead of `pipx install`. Use the pipx command from step 3.

**Something else**
[Open an issue](https://github.com/saschawilhelm-wq/Audio_-Help_-Kit-/issues/new/choose) and paste what the terminal shows.

## Updating and removing

When a new version is out, run the step 3 command again with the new version number in the link, plus:
- Windows: `py -m pip install --upgrade <link>`
- macOS/Linux: `pipx install --force <link>`

To remove Audio Help Kit:
- Windows: `py -m pip uninstall audio_help_kit`
- macOS/Linux: `pipx uninstall audio_help_kit`
