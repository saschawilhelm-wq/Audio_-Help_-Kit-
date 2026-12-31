# Roadmap

Timelines are rough estimates for one person working part-time.

## Phase 0: Foundation (1 to 2 weeks)

- [x] Repository, MIT license, README
- [x] Tech stack decided: Python, ffmpeg (ebur128 filter) for measurement, CLI first
- [x] Platform target table as its own data file with source and date per entry (Spotify, Apple Podcasts, YouTube, Amazon Music, Deezer)
- [ ] Test material: 5 to 10 real episodes (with permission, anonymized) covering too quiet, too loud, clipping, level jumps between speakers

## Phase 1: Loudness core (4 to 6 weeks)

- [x] Read WAV, MP3, M4A
- [x] Measure integrated loudness, true peak, loudness range
- [x] Plain-language report: what is, what should be, what to do. Traffic light, not a wall of numbers
- [x] Optional correction: normalize to platform target, true peak limiting, output as new file, original untouched
- [x] Command line interface

## Phase 2: First public release (2 weeks)

- [x] Documentation: install in three steps, examples, FAQ
- [ ] Release v0.1 on GitHub
- [x] Issue template for feedback
- [ ] 5 testers from the association's podcasts

## Phase 3: More checks (6 to 8 weeks)

- [x] Noise floor detection, hints on room and mic distance
- [x] Level differences between speakers (interview podcasts): names the quiet passages, not the person
- [x] Clipping locations with timestamps
- [x] Silence and dropouts
- [x] Every check follows the same pattern: finding, explanation, recommendation

## Phase 4: Make it accessible (6 to 8 weeks)

- [x] Simple interface: drop a file, get a report, click "fix" (local web app or small desktop window)
- [x] German and English
- [ ] Batch mode: check a whole season at once
- [ ] "My podcast" preset: set target platforms once, then one click

## Phase 5: Community (ongoing)

- [ ] Contributor guide, good first issues
- [ ] Platform target table maintained by the community
- [ ] Workshop material "Good podcast sound in 5 steps" in the repo, so tool and knowledge live together
- [ ] Presentation at Leipzig lauscht

## Out of scope for now

AI mastering, voice enhancement, anything that needs a cloud service. The gap this project fills is small and specific; keeping it that way is the point.
