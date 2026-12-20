<p align="center"><img src="./assets/banner.zh.svg" width="100%" alt="cody-talk-craft · 从口播稿到分轨视频"></p>

<h1 align="center">cody-talk-craft</h1>
<p align="center"><strong>把口播稿和已有素材剪成带字幕的视频，保留三条独立音轨。</strong></p>
<p align="center"><strong>中文</strong> · <a href="./README.en.md">English</a> · <a href="./LICENSE">PolyForm Noncommercial 1.0.0</a></p>
<p align="center"><a href="#about">功能</a> · <a href="#install">安装</a> · <a href="#start">上手</a> · <a href="#outputs">导出</a> · <a href="#privacy">费用与隐私</a> · <a href="#limits">限制</a> · <a href="#test">测试与反馈</a></p>

<h2 id="about">从分镜开始</h2>

把稿子交给支持 Agent Skills 的助手，让它逐段标出谁来讲、画面放什么、还缺哪些录音。确认分镜后，脚本在本地用 FFmpeg 合成视频。想把背景音乐调轻、保留一句现场原声，或只改一行字幕，都可以从分轨素材继续剪。

<p align="center"><img src="./assets/workflow.zh.svg" width="100%" alt="口播稿、分镜、授权素材、本地合成和分轨交付流程"></p>

| 需求 | 入口 | 交付 |
| --- | --- | --- |
| 多段出镜穿插旁白、动态讲解卡或已有动画 | [long.py](./scripts/long.py) | 24 fps 成片、干净画面、三条音轨和 SRT |
| 试剪一段出镜和一张卡 | [edit.py](./scripts/edit.py) | 30 fps 成片、干净画面、混音和 SRT，可选实验性剪映草稿 |
| 只想先看能否跑通 | [离线测试](#test) | 用色块和正弦波检查输出，临时素材自动清理 |

<h2 id="install">安装</h2>

选择一个助手运行对应命令。也可以下载仓库并把含 [SKILL.md](./SKILL.md) 的目录交给助手。熟悉命令行的读者可以直接使用脚本。

```sh
# Codex
npx skills add codyxue06/cody-talk-craft -g -a codex

# Claude Code
npx skills add codyxue06/cody-talk-craft -g -a claude-code
```

脚本需要 Python 3.12、[uv](https://docs.astral.sh/uv/)、[FFmpeg](https://ffmpeg.org/)（含 libx264）、ffprobe 和支持文稿语言的字体。只有上面的安装命令需要 Node.js 和 npx。首次下载依赖需要联网，缓存就绪后可用 `uv run --offline`。本地剪辑无需 Flow 账号。

<h2 id="start">上手</h2>

**给助手的指令**

> 用 cody-talk-craft 拆这份口播稿。保留我改过的台词，先列分镜、缺少的素材和每段字幕时间。只用我提供的授权视频与录音，确认后离线合成，给我带字幕成片和剪映分轨素材。不要上传或生成付费镜头。

**直接跑一个 11 秒示例**

先看[分镜说明](./examples/storyboard.md)。以下命令在仓库根目录运行。准备一个独立的工作目录，把你自己的文件放进去。仓库不提供视频和音频。

```sh
mkdir work
cp examples/board.json work/board.json
```

| 文件 | 示例用法 |
| --- | --- |
| `opening.mp4` | 带声视频，从 0.25 秒开始取 3 秒 |
| `voice.wav` | 中间 5 秒讲解卡的旁白 |
| `closing.mp4` | 带声视频，从头取 3 秒 |
| `music.wav` | 11 秒背景音乐。无需音乐时删除分镜的两个背景字段 |

按录音修改 [board.json](./examples/board.json) 的副本。素材路径相对分镜文件。每条 `cues` 写成 `[开始秒, 结束秒, "字幕"]`，从本段零秒算起。例如第二段的 0–2 秒会出现在成片的 3–5 秒。

```sh
uv run --no-project --python 3.12 --with pillow==13.0.0 python -B scripts/long.py work/board.json --out work/export
```

字体缺字时追加 `--font "$FONT"`，将 FONT 设为可用的字体文件。改剪请使用新的输出目录。完整参数和短片听写、配音、修订步骤见 [SKILL.md](./SKILL.md)。

<h2 id="outputs">在剪映或其他编辑器中继续剪</h2>

多镜头模式会检查时长、轨道结构和完整解码。打开 `work/export/final.mp4` 复听。要继续剪，在 1280×720、24 fps 的项目里从零秒对齐以下文件。

| 文件 | 内容 |
| --- | --- |
| `clean.mp4` | 无声、无新增对白字幕，保留卡片正文和素材已有文字 |
| `on-camera.wav` | 出镜段声音 |
| `narration.wav` | 旁白段声音 |
| `background.wav` | 背景声，未提供时为静音 |
| `subtitles.srt` | 可单独导入的 UTF-8 字幕 |

三条 WAV 均为全长、48 kHz 单声道。预览含混音，别再把预览声音叠进项目。`timeline.json` 记录切点和帧数。短片模式的文件名不同，见 [Skill 指南](./SKILL.md)。

<h2 id="privacy">费用与隐私</h2>

- 本地渲染和离线测试不消耗 Flow 积分。助手服务、下载依赖和第三方生成可能另有成本。先确认助手能否读取或上传工作区内容。
- 可选的 [gflow-cli](https://github.com/ffroliva/gflow-cli) 是第三方客户端。**询价也会上传照片和提示词**，零报价时可能直接生成。先取得肖像、素材和上传授权。检查余额也可能打开浏览器。
- 脚本单次上限 24 积分，报价有效期不足 900 秒。上限不代表实际价格，跨目录没有总预算控制。超时或失败先查历史与扣费，保留提交锁，禁止自动重试。
- 只用有权处理的素材。工作文件、草稿路径、日志和账号信息请留在本地。公开反馈只附脱敏步骤和合成测试数据。

<h2 id="limits">能力边界</h2>

分镜与字幕需按实际录音校对。内置卡逐行显示文字，复杂动画请先渲成视频。多镜头模式按场景分配声音，无法从混音中分离同时讲话的人，也不克隆声音。多镜头交付标准素材。短片 JSON 草稿是实验功能，引用本机文件，剪映版本兼容性没有保证。可选生成路径未验证公开版真实登录和付费流程。

<h2 id="test">离线测试与反馈</h2>

首次允许联网准备环境时运行第一行。之后第二行可断网运行，无需真人素材、模型或账号。找不到中文字体时在第二行追加 `--font "$FONT"`。

```sh
uv run --no-project --python 3.12 --with pillow==13.0.0 --with pyJianYingDraft==0.3.1 python -c "import PIL, pyJianYingDraft"
uv run --offline --no-project --python 3.12 --with pillow==13.0.0 --with pyJianYingDraft==0.3.1 python -B scripts/test_offline.py
```

最后应看到 `PASS long mode`。测试模拟报价和扣费异常，不发真实请求。请参阅[反馈与授权](./CONTRIBUTING.md)、[安全报告](./SECURITY.md)。

<h2 id="license">许可证</h2>

本项目采用 [PolyForm Noncommercial 1.0.0](./LICENSE)。你可以按协议为非商业目的使用、修改、复用和分发本项目。分发全部或部分代码时，请向接收者提供协议全文或[官方链接](https://polyformproject.org/licenses/noncommercial/1.0.0)，并附上 [NOTICE](./NOTICE) 中以 `Required Notice:` 开头的声明。

超出许可范围的商业用途需要另行授权。请参阅[商业授权申请说明](./CONTRIBUTING.md)。
