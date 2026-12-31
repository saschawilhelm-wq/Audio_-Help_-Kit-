# FAQ

*Deutsche Fassung: [faq.de.md](faq.de.md)*

## 1. Does my audio get uploaded anywhere?

No. Audio Help Kit runs entirely on your computer. Your episode never leaves it, nothing is sent to a server, and there is no tracking. After installation it works without an internet connection.

## 2. What do "loudness", "LUFS" and "peaks" mean?

**Loudness** is how loud your whole episode sounds on average, measured the way human hearing works. The unit is **LUFS**. Numbers closer to zero are louder: -14 LUFS is louder than -16 LUFS. One step (1 LU) is the same as 1 dB on your fader.

Platforms and podcast apps adjust the volume of episodes so listeners don't have to reach for the volume button between shows. If your episode is much quieter than the platform's target, it sounds weaker next to other podcasts. If it is much louder, it gets turned down, and the effort you spent making it loud is wasted.

**Peaks** are the loudest short moments: a laugh, a plosive "p", a door. If they come too close to the maximum a file can hold, they can distort when the platform converts your file to its own format. That's why each platform has a peak limit, e.g. -1 dB.

You don't have to remember any of this. The report tells you in plain words what to change.

## 3. I publish everywhere through my podcast host. Which platform do I pick?

Most hosts send the same file to every platform, so you need one file that works everywhere. Our recommendation: **`--platform apple_podcasts`**, i.e. -16 LUFS with peaks at most -1 dB. That is Apple's official recommendation and the common podcast standard; Audio Help Kit uses the same values for YouTube, Amazon Music and Deezer.

The only difference is Spotify, which aims for -14 LUFS. Spotify turns quieter files up, but only as far as their peaks allow, so a -16 file may play up to about 2 dB quieter there. If most of your listeners are on Spotify, use `--platform spotify` instead; on Apple that file is then a bit louder than recommended.

To see how one file does everywhere at once:

```
audio-help-kit check episode.mp3 --platform all
```

## 4. Does `fix` change how my episode sounds? Is my original safe?

Your original is never changed. `fix` always writes a new file next to it, named `..._normalized` (e.g. `episode_normalized.mp3`). In the app (`audio-help-kit app`) you save that new file with a click; it goes to your Downloads folder.

`fix` turns the whole episode up or down by the same amount, like moving one fader. It doesn't compress, EQ or "master" anything. Only if turning it up would push the loudest moments over the platform's peak limit does a limiter catch those short peaks. The output tells you when that happened.

One thing to know: if an episode is very quiet, turning it up also turns up background noise. In that case it's worth recording with a bit more level next time.

## 5. Which file should I check: my WAV export or the MP3 I upload?

**Check the file you upload.** That is what your listeners get.

**Fix the uncompressed file if you have it** (WAV, AIFF, FLAC): run `fix` on the WAV, make your MP3 from the `_normalized` WAV, and check that MP3 once more, because converting to MP3 can raise peaks slightly. The WAV is also the better file for finding clipping and dropouts: in an MP3 they leave hardly any traces.

If you only have the MP3, `fix` works on it too. It then has to encode the file once more, which costs a tiny bit of quality, and the output tells you so.

---

Another question? [Ask it here](https://github.com/saschawilhelm-wq/Audio_-Help_-Kit-/issues/new/choose).
