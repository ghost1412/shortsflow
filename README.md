<p align="center"><img src="assets/branding/logo-192.png" width="72" height="72" alt="ShortsFlow logo" /></p>

<h1 align="center">ShortsFlow</h1>

<p align="center"><b>Drop in a podcast or interview, get captioned vertical clips.<br/>Installed on your PC: no account, no API key, no upload.</b></p>

<p align="center">Free and open source (MIT), on your own PC: no watermark, no credits, no subscription.<br/>Also highlights videos, dubs, recaps, voice-overs, narrated explainers and YouTube uploads.</p>

<p align="center">
  <a href="https://pypi.org/project/shortsflow/"><img src="https://img.shields.io/pypi/v/shortsflow?style=flat&logo=pypi&logoColor=white&color=3775A9" alt="PyPI version" /></a>
  <a href="https://pypi.org/project/shortsflow/"><img src="https://img.shields.io/pypi/pyversions/shortsflow?style=flat&logo=python&logoColor=white" alt="Python versions" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-green?style=flat" alt="MIT License" /></a>
  <a href="https://github.com/ghost1412/shortsflow/actions/workflows/tests.yml"><img src="https://github.com/ghost1412/shortsflow/actions/workflows/tests.yml/badge.svg" alt="Tests" /></a>
  <a href="https://github.com/ghost1412/shortsflow/stargazers"><img src="https://img.shields.io/github/stars/ghost1412/shortsflow?style=flat&logo=github" alt="GitHub stars" /></a>
  <a href="https://glama.ai/mcp/servers/ghost1412/shortsflow"><img src="https://glama.ai/mcp/servers/ghost1412/shortsflow/badges/score.svg" alt="ghost1412/shortsflow MCP server" /></a>
</p>

<p align="center">
  <img src="demos/hero_before_after.gif" width="520" alt="Left: an 11-minute two-person interview. Right: the 21-second vertical Short ShortsFlow made from it, with word-by-word captions and a crop that follows the speaker" />
  <br/><sub>The crop follows the faces and tries to cut to whoever is talking (it can pick the wrong person). Clip from <a href="https://commons.wikimedia.org/wiki/File:Technoculture-on-EuroScientist_-9_Sabina_Lonelli.webm">Technoculture on EuroScientist #9, Sabina Leonelli</a> by Federica Bressan, <a href="https://creativecommons.org/licenses/by/3.0/">CC BY 3.0</a>, cropped and captioned.</sub>
</p>

<p align="center"><b>Try it:</b> <a href="https://github.com/ghost1412/shortsflow/releases/latest/download/ShortsFlow-Setup.exe">Windows installer</a>, or <code>pip install "shortsflow[clip]"</code> then <code>shortsflow clip sample</code> (a 10 MB public-domain video, about 7 minutes with a GPU).<br/>If it saves you a subscription, a &#11088; helps other people find it.</p>

## Why ShortsFlow

| | ShortsFlow | Hosted clippers (Opus Clip, Klap, Vizard) |
|---|---|---|
| Price and watermark | Free, MIT, no watermark | Check their pages: plans and limits change |
| Your video | Clipped on your own PC | Uploaded to their servers |
| Find a moment by meaning | `--find "where they discuss pricing"` uses your LLM (a Gemini key or local Ollama); with neither it matches keywords | Check their pages |
| Edit by transcript | `--cut "you know"` removes the words you name | Check their pages |
| Use it from an AI assistant | MCP server for Claude, Cursor and others | Check their pages |
| Automation | REST API with webhooks, a folder watcher, a command line | Check their pages |
| Works offline | Whisper, Ollama and Kokoro all run locally, so no key and no internet once models are downloaded | No: they run on their servers |
| Beyond clips | Highlights video with chapters and a cold open, dubbing, recaps, narrated explainers | Check their pages |
| Setup | You install it, with a large first download | Nothing to install, and they may be more polished |
| Where they win | Hosted tools are one click in a browser, and their picking of moments has had more tuning and user feedback than ours | |

Ask for a moment and clean it up in one go (on the interview above; `--cut` needs no AI model):

```bash
shortsflow clip interview.mp4 --count 1 --find "why open science matters" --cut "you know"
# 1 clip, 21 s, picked because it "discusses the United Nations recognizing open science as a key pillar" (moment picked with Gemini)
# --cut removed 5 spans (1.8 s)
```

A highlights video from the same interview (titles written with Gemini):

```bash
shortsflow run --source_video interview.mp4 --extract_mode long --target_duration 180 --reel_captions --use_remotion
# a 2:50 video that opens on the teaser "There is something that I had never thought about."
# chapters for the description:
#   0:00 Movement in open access publishing
#   1:03 Open science and research assessment
#   1:44 History of the open science movement
#   2:12 UN support for open science
```

Our own moment-picking numbers, with their weak spots, are in [docs/BENCHMARKS.md](docs/BENCHMARKS.md).

<p align="center">
  <img src="demos/demo_case_9x16.gif" width="240" alt="A case explainer made from one web page: an animated diagram over stock footage, a source chip and captions" />
  <br/><sub><b>Explain it:</b> one web page in, a narrated explainer with an animated diagram out (<code>--mode CASE</code>).</sub>
</p>

<a name="try-it-in-two-minutes"></a>

## Install

**Windows:** [⬇ Download ShortsFlow-Setup.exe](https://github.com/ghost1412/shortsflow/releases/latest/download/ShortsFlow-Setup.exe), open **ShortsFlow**, press **Try a 2-minute sample**, then **Start**. The installer is small, but the first run downloads about 2 GB (about 5 GB with an NVIDIA card) and takes several minutes. It is not code-signed yet: if Windows shows a blue box, choose **More info**, then **Run anyway**.

**Any OS** (needs Python 3.10+ and FFmpeg):

```bash
pip install "shortsflow[clip]"
shortsflow doctor              # "FIX" is needed to clip; "optional" adds features
shortsflow clip my_video.mp4   # vertical clips with plain captions
shortsflow clip sample         # no video yet? try the 10 MB public-domain sample (3 clips in about 7 minutes on our test PC with an NVIDIA GPU)
```

**The look of the demo:** animated captions (these need [Node.js](https://nodejs.org) 18+), and a crop that tries to cut to whoever speaks (`--layout auto`; it can pick the wrong person):

```bash
shortsflow init                # once: sets up the animated captions
shortsflow clip my_video.mp4 --captions --layout auto
```

**Mac or Linux, one line** (needs Python 3.10+ and FFmpeg; installs into `~/.shortsflow`):

```bash
curl -fsSL https://raw.githubusercontent.com/ghost1412/shortsflow/main/install.sh | sh
```

**Without installing:** [open it in Colab](https://colab.research.google.com/github/ghost1412/shortsflow/blob/main/ShortsFlow_Colab.ipynb). It runs on Google's servers, not your PC: you need a Google account, your video goes to Google, and setup takes a few minutes.

No account or API key is needed to clip a video. If it saves you a subscription, a ⭐ helps other people find it.

## What you can make

| | What you get | Good to know |
|---|---|---|
| ✂️ **Shorts** | Suggested moments from a long video as 9:16 clips framed on faces. Options: animated captions, a cut to the speaker (it can still pick the wrong person), an opening on the strongest line, silences cut | You choose which to keep. Each clip gets a "worth a look" note when its opening, ending or silence stands out, with a one-click fix in the app |
| 🎬 **Highlights video** | One video of the strongest moments it finds, in their original order, at about the length you choose; chapter titles, and a short teaser line first (`--highlights cold_open=off` to skip it). Game recordings: `--highlights full` keeps all the play and cuts only menus and loading screens (a vision model looks: Gemini with a key, else local Ollama) | Landscape, like the source |
| 🌍 **Dubbing** | Your video in another language, with translated subtitles. It can give up to 4 speakers different voices, told apart by pitch | Computer voices: no voice cloning, no lip-sync. Similar voices can get mixed up |
| 🧳 **Recaps** | Trips, weddings and events: a hook, title cards, a closing card and an itinerary, tall or wide | Can copy the pace of a reel you like |
| 🎙️ **Voice cloning** | A voice-over in your own voice from a 10 to 30 second recording, in seven tones | Needs a local voice server. Your voice, or a consenting person's |
| ⬆️ **YouTube upload** | Publish to your own channel, now or scheduled (the app must stay open) | Needs your own Google OAuth client; Google may keep uploads private until it reviews it. Other platforms go through Upload-Post, not yet tested with a live account |

Also: [explainer videos](docs/GUIDE.md#the-case-explainer-videos-written-from-your-sources) written from a web page or PDF, [talking presenters](docs/GUIDE.md#presenters-a-host-who-talks), animations, photo reels, quiz and facts shorts, and game clips.

## Game clips

<p align="center">
  <img src="demos/demo_game_framing.gif" width="480" alt="The same moment of a racing game as two vertical clips: on the left cropped to fill the screen, on the right the whole picture with its speedometer and map over a blurred copy" />
  <br/><sub>One moment, two views. <b>Left:</b> cropped to fill the screen (bigger car, no speedometer or map), <code>--game_framing crop</code>. <b>Right:</b> the whole picture, <code>--game_framing fit</code>. Left on automatic, ShortsFlow chooses between them.</sub>
</p>

```bash
shortsflow clip gameplay.mp4 --content game                      # automatic framing
shortsflow clip gameplay.mp4 --content game --game_framing fit   # always keep the whole picture
```

## No command line needed

<p align="center">
  <img src="demos/webui_review.jpg" width="640" alt="The browser app after a run: two finished shorts, each with a score, the reason it was picked and an editor" />
  <br/><sub>Open the app, pick a card, then review, edit and publish. Shown: shorts made from a public-domain NASA video.</sub>
</p>

**Use it from Claude Desktop or Cursor:** after `pip install shortsflow`, add this to the assistant's MCP settings (the file is `claude_desktop_config.json` for Claude Desktop), then ask it to "clip this video" or "make an explainer from this link". Renders run on your PC.

```json
{"mcpServers": {"shortsflow": {"command": "shortsflow", "args": ["mcp"]}}}
```

Prefer a terminal? `shortsflow clip interview.mp4 --captions`. There is also Docker, a REST API, an MCP server for AI agents and a daily GitHub Action. [All commands](docs/GUIDE.md#what-it-makes).

## Your PC, your choice of AI

- **Clipping needs no cloud:** Whisper transcribes and FFmpeg renders on your PC.
- **Write with any model:** Ollama, Gemini, OpenAI, Claude, DeepSeek, Groq, OpenRouter or any OpenAI-compatible server. Looking at pictures works with Gemini or Ollama. [Set it up](docs/GUIDE.md#bring-any-ai-model-or-run-it-on-your-own-pc).
- **Know what leaves:** with AI keys or online features, text, pictures or videos can be sent to those services, and the default narration voice (Microsoft Edge) is online. If you choose a model, your text goes only to it; only Automatic tries others. [Full privacy list](docs/GUIDE.md#privacy-what-leaves-your-pc).

## How good are the picks?

Without an AI key, the picker's suggestions often differ from what a person would choose, so review them. [How we measure clip quality, with the weak spots](docs/BENCHMARKS.md).

The checks run offline on four public videos, with no render: without an AI key, only 36% of the reference moments are among the picker's top 8 suggestions (recall@8 0.36; the reference moments were labelled by an AI model, not by people), the speaker switch shows the right person for 61% of the talk on one saved interview clip and the wrong one for 0 s, and no highlight reel moment opens on a filler or half sentence (by our own opening rules). These sets are small, so read them as regression checks.

## Help and contributing

- Something wrong? [Open an issue](https://github.com/ghost1412/shortsflow/issues) with the output of `shortsflow doctor --report` (no keys or folder names in it).
- [Guide](docs/GUIDE.md) · [All features and options](docs/FEATURES.md) · [Roadmap](ROADMAP.md)
- Footage credits. Podcast demo: [Lila Rose Podcast E143](https://www.youtube.com/watch?v=VIq8L_ZeqkA) by Lila Rose, shared on YouTube under the [Creative Commons Attribution licence](https://creativecommons.org/licenses/by/3.0); cropped, re-framed and captioned (changes made). Game demo: the author's own recording of Need for Speed Rivals; the game and its content belong to Electronic Arts, which does not endorse ShortsFlow. Explainer demo: made from a Wikipedia article; any stock footage in it is from [Pexels](https://www.pexels.com).

## License

MIT. Remotion (animated captions) has its own licence for companies above its size threshold; see [remotion.dev/license](https://remotion.dev/license).

<img src="https://hitscounter.dev/api/hit?url=https%3A%2F%2Fgithub.com%2Fghost1412%2Fshortsflow&label=&icon=github&color=%23198754&message=&style=flat&tz=UTC">
