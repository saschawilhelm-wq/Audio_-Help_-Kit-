# Audio Help Kit

Open-source loudness check and normalization tool for independent podcasters.

Most indie podcasts don't fail on content, they fail on sound: wrong loudness, levels that jump between episodes, files that sound off on Spotify, Apple Podcasts or YouTube. Hiring an audio engineer for every episode isn't realistic for most of them. Audio Help Kit lets podcasters check and fix the basics themselves.

## What it does

- Measures integrated loudness (LUFS), true peak and loudness range of a finished episode
- Explains in plain language what's wrong and what to do about it
- Normalizes the file to the target of the platform you publish on, if you want it to
- Never touches your original file; corrected audio is written as a new file

## Status

Early development. Phase 1 (loudness core, command line) is in progress. See [ROADMAP.md](ROADMAP.md).

## Who is behind this

Built by Sascha Wilhelm, audio engineer and member of Podcast Allianz e.V. (Leipzig), a non-profit supporting independent podcasters. The first users and testers are the podcasts supported through the association.

## Contributing

Issues and pull requests are welcome. If you want to help, the platform loudness target table (`targets/platforms.yaml`) is a good place to start: targets change, and keeping them current is useful to everyone.

## License

MIT, see [LICENSE](LICENSE).
