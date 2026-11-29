# Start prompt for Claude Code

Open the repository folder in the terminal, start `claude`, and paste the prompt below. CLAUDE.md in the repo root is picked up automatically and carries the project rules.

---

Read CLAUDE.md, README.md and ROADMAP.md. We are starting Phase 0 and Phase 1 of Audio Help Kit.

Step 1, Phase 0 foundation. Set up the Python project: pyproject.toml with the package name audio_help_kit, dependencies typer and pyloudnorm, dev dependency pytest. Create the module structure from CLAUDE.md with empty files and docstrings. Create targets/platforms.yaml with entries for Spotify, Apple Podcasts, YouTube, Amazon Music and Deezer. For every entry, look up the current official loudness and true peak recommendation, put the source URL and today's date in the file. If you can't verify a value from an official source, mark it as unverified rather than guessing. Add a .gitignore for Python. Add a short CONTRIBUTING.md. Commit.

Step 2, Phase 1 loudness core. Build in this order, one commit each:

1. measure.py: run ffmpeg with the ebur128 filter on an input file, parse integrated loudness, true peak and loudness range from its output. Check at startup that ffmpeg exists and give a clear install hint if not. Write a test that generates a sine tone with numpy at a known level, writes it as WAV, and checks the measurement is within 0.5 LU of the expected value.

2. targets.py: load platforms.yaml, give me a function that returns the target for a platform name, with a clear error listing the available platforms if the name is unknown.

3. report.py: take a measurement and a target, return the structured result from CLAUDE.md (status, value, target, messages and recommendations in German and English). Write the messages for a podcaster who doesn't know what LUFS is. Three cases: too quiet, too loud, fine. True peak too hot is its own finding.

4. normalize.py: apply gain to reach the target loudness and a true peak limiter via ffmpeg (loudnorm filter in two-pass mode). Output is a new file next to the original with the suffix _normalized. Never touch the original. Test with the sine tone from step 1.

5. cli.py: two commands. `audio-help-kit check FILE --platform spotify` prints the report, `audio-help-kit fix FILE --platform spotify` normalizes and prints before and after. Default language German, `--lang en` switches. Support `--platform all` for check.

After each step, run the tests and show me the output. If anything in the plan looks wrong to you from an audio engineering point of view, stop and tell me before building it. Don't add features beyond this list.

---

## Follow-up prompts for later phases

Phase 2: "Read ROADMAP.md Phase 2. Write the installation guide in docs/, an examples section in README.md, a FAQ with the five questions a podcaster would ask first, and a GitHub issue template for bug reports and feedback. Then prepare release v0.1: version bump, changelog, tag."

Phase 3: "Read ROADMAP.md Phase 3. Add the next check: noise floor. Measure the level of the quietest sections, compare against a sensible threshold for speech, and report it in the same structure as the loudness check. Explain to the podcaster what causes it (room, mic distance, gain staging) and what to try. Test with a synthetic signal that has a known noise floor."
