# 给最后一句留点空间 · Leave room for the last word

一条 11 秒的原创示例。先让出镜者抛出问题，再用卡片列出两步操作，最后回到出镜者给听众一个可执行的检查。对应 [board.json](./board.json)。

This original 11-second example opens with a question, switches to a two-step card, then returns to the speaker for a listening test. The JSON uses local cue times. The table below shows the assembled timeline.

| 时间 / Time | 素材 / Source | 内容 / Script |
| --- | --- | --- |
| 0–3 s | opening.mp4 · from 0.25 s | 为什么结尾总听不清？ / Why does the last word get lost? |
| 3–8 s | voice.wav + animated card | 调低背景音乐，听清句尾再切镜头。 / Turn down the music. Let the sentence finish before cutting. |
| 8–11 s | closing.mp4 · from 0 s | 试试用手机外放听一遍。 / Try listening on your phone speaker. |

前后两段视频要带声音，第一段至少 3.25 秒，最后一段至少 3 秒。旁白准备 5 秒，背景音乐准备 11 秒。可删除 JSON 中的 background 和 background_gain，保留等长静音背景轨。替换台词后，请按录音重新标注字幕。

Supply two videos with audio (at least 3.25 and 3 seconds), 5 seconds of narration and 11 seconds of music. Remove both background fields to keep a silent music track. Retiming the cues is essential when replacing the speech. No media files are bundled.
