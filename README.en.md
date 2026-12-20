<p align="center"><img src="./assets/banner.svg" width="100%" alt="cody-talk-craft · From script to multitrack video"></p>

<h1 align="center">cody-talk-craft</h1>
<p align="center"><strong>Edit a talking-head video from your script and footage. Keep the captions and three audio tracks separate.</strong></p>
<p align="center"><a href="./README.md">中文</a> · <strong>English</strong> · <a href="./LICENSE">Noncommercial study and research only</a></p>
<p align="center"><a href="#about">Overview</a> · <a href="#install">Install</a> · <a href="#start">Quick start</a> · <a href="#outputs">Exports</a> · <a href="#privacy">Costs and privacy</a> · <a href="#limits">Limits</a> · <a href="#test">Tests and feedback</a></p>

<h2 id="about">Start with a storyboard</h2>

Ask an Agent Skills-compatible assistant to mark who speaks, what appears on screen and which recordings are missing. Review the plan, then render locally with FFmpeg. The separate tracks let you lower music, replace narration or edit captions without recutting the picture.

<p align="center"><img src="./assets/workflow.svg" width="100%" alt="Script, storyboard, authorized media, local rendering and separate tracks"></p>

| Task | Entry point | Output |
| --- | --- | --- |
| Alternate speakers, narration, animated cards and existing clips | [long.py](./scripts/long.py) | 24 fps preview, clean picture, three audio tracks and SRT |
| Try one shot and one card | [edit.py](./scripts/edit.py) | 30 fps preview, clean picture, audio mix, SRT and an optional experimental Jianying draft |
| Check the setup without footage | [Offline tests](#test) | Temporary color bars and tones, removed after testing |

<h2 id="install">Install</h2>

Choose the command for your assistant. You can also download the repository and point your assistant to the folder containing [SKILL.md](./SKILL.md), or run the Python scripts directly.

```sh
# Codex
npx skills add codyxue06/cody-talk-craft -g -a codex

# Claude Code
npx skills add codyxue06/cody-talk-craft -g -a claude-code
```

Use Python 3.12, [uv](https://docs.astral.sh/uv/), [FFmpeg](https://ffmpeg.org/) with libx264, ffprobe and a font that covers your script. Only the installer above needs Node.js and npx. Download dependencies once, then use `uv run --offline` with the cached environment. Local rendering needs no Flow account.

<h2 id="start">Quick start</h2>

**Prompt for an assistant**

> Use cody-talk-craft to storyboard this script. Preserve my edits and list missing files, shots and local caption timings. After I review the plan, render locally using only my authorized videos and recordings. Deliver a captioned preview and separate editing tracks. Do not upload media or generate paid shots.

**Run the 11-second example**

Read the [storyboard](./examples/storyboard.md). From the repository root, create a separate workspace and supply the files below. No footage, recordings or music are bundled.

```sh
mkdir work
cp examples/board.json work/board.json
```

| File | Use in the example |
| --- | --- |
| `opening.mp4` | Video with sound, 3 seconds starting at 0.25 s |
| `voice.wav` | 5 seconds of narration over the card |
| `closing.mp4` | Video with sound, first 3 seconds |
| `music.wav` | 11 seconds of music. To omit it, remove both background fields |

Edit your copy of [board.json](./examples/board.json). Paths resolve relative to the JSON file. Each cue is `[start_seconds, end_seconds, "text"]` relative to its scene. The first two seconds of the second scene become seconds 3–5 in the preview.

```sh
uv run --no-project --python 3.12 --with pillow==13.0.0 python -B scripts/long.py work/board.json --out work/export
```

If glyphs are missing, set FONT to a suitable font file and append `--font "$FONT"`. Choose a fresh output folder for revisions. The [agent instructions](./SKILL.md) include the short-form workflow, Mandarin transcription and revision commands in Chinese.

<h2 id="outputs">Continue editing in Jianying or another editor</h2>

Multi-scene rendering checks duration, stream structure and full decoding. Review `work/export/final.mp4`. To edit, align these files at time zero in a 1280×720, 24 fps project.

| File | Content |
| --- | --- |
| `clean.mp4` | Silent picture without added dialogue captions. Card text and text embedded in source clips remain visible |
| `on-camera.wav` | Sound from on-camera scenes |
| `narration.wav` | Sound from narration scenes |
| `background.wav` | Background audio, silent if omitted |
| `subtitles.srt` | UTF-8 captions for separate import |

All three WAV files are full-length, 48 kHz mono. Mute the preview if you import it alongside the stems. The renderer writes cut points and frame counts to `timeline.json`. Short mode uses different filenames.

<h2 id="privacy">Costs and privacy</h2>

- Local rendering and offline tests use no Flow credits. Assistant services, downloads and third-party generation may incur costs. Check what your assistant can read or transmit.
- Optional [gflow-cli](https://github.com/ffroliva/gflow-cli) is a third-party client. **Even requesting a quote uploads the image and prompt.** A zero-price request can generate immediately. Obtain permission for likenesses, media use and upload first. Balance checks may open a browser.
- The wrapper caps each submission at 24 credits and rejects quotes aged 900 seconds or more. The cap is not a price guarantee. Track the total across folders yourself. After a timeout, keep the locks and check history and billing before taking further action. Never retry automatically.
- Keep recordings, drafts, absolute paths, receipts and account data private. Use synthetic examples and redacted steps in public reports.

<h2 id="limits">Limits</h2>

Check cuts and captions against the recording. Built-in cards reveal text line by line. Render custom animation separately. The renderer routes audio by scene and cannot isolate overlapping speakers from a mix. It does not clone voices. Multi-scene mode exports standard media files. Short-mode JSON drafts reference local paths and may fail to open in some Jianying versions. Live authentication and billing through the public generation client remain unverified.

<h2 id="test">Offline tests and feedback</h2>

Run the first command once with network access to cache the environment. Run the second offline without real media, model weights or an account. For the Chinese test fixtures, append `--font "$FONT"` if needed.

```sh
uv run --no-project --python 3.12 --with pillow==13.0.0 --with pyJianYingDraft==0.3.1 python -c "import PIL, pyJianYingDraft"
uv run --offline --no-project --python 3.12 --with pillow==13.0.0 --with pyJianYingDraft==0.3.1 python -B scripts/test_offline.py
```

Look for `PASS long mode` at the end. Billing and failure responses are simulated. See [Feedback and permissions](./CONTRIBUTING.md) and [Security](./SECURITY.md).

<h2 id="license">License</h2>

You may install, run and privately experiment with this project for noncommercial study and research only. Get prior written authorization from the author before sharing or mirroring the project, distributing modifications, reusing code or Skill instructions in another project, or using it commercially, including client work, ads and monetized videos.

See the [full license](./LICENSE) and [copyright notice](./NOTICE). Follow the [permission request instructions](./CONTRIBUTING.md) to apply through GitHub.
