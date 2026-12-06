<div align="center">

<img src="assets/hero-en.svg" alt="Concept illustration, not a real publishing record: one message goes through an AI assistant and vpub on your computer to five platforms, with Bilibili and YouTube verified, Douyin submitted and unverified, Instagram publishing and X queued" width="100%">

<br>

<a href="https://github.com/whitecarp/publishops-crosscast/releases"><img src="https://img.shields.io/badge/version-0.17.1%20alpha-f59e0b" alt="Version 0.17.1 alpha"></a> <img src="https://img.shields.io/badge/python-3.10%E2%80%933.14-3776ab" alt="Python 3.10–3.14"> <img src="https://img.shields.io/badge/Windows-tested-555" alt="Windows tested"> <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-17213a" alt="MIT License"></a>

[简体中文](README.md) | [繁體中文](README_ZH_TW.md) | **English**

</div>

## 💡 What it is

You finish a video, and then you still have to write titles for every platform, refit the cover and upload it five times. **CrossCast lets your AI assistant do all of that.** Say one sentence, and it writes copy for each of Bilibili, YouTube, Douyin, Instagram and X and fits the covers; then vpub on your computer submits to each platform in turn. After that, edits, comment replies and stats can go through it too.

> 🎬 Five platforms · 🤖 Works with Codex and Claude Code · 🔑 No extra API key · 🛡️ Safety rails on · 🆓 Free, open-source core

<p align="center">
  <img src="assets/console-dashboard-en.png" alt="Screenshot of the CrossCast vpub ui local console overview showing sample records and platform statuses" width="100%">
  <br>
  <sub><code>vpub ui</code> local read-only console (sample data shown; supports light/dark themes and Chinese/English switching).</sub>
</p>

## 🧾 Four things it takes care of after that one message

### One message, every platform
Say one sentence: your AI assistant writes titles and descriptions for each platform and fits the covers, and vpub posts only to the platforms you chose. A platform is never added just because you're signed in to it. `vpub go final-crosscast` publishes a prepared folder: it fits the covers, checks it, posts it and reads it back.

### Idempotent, no double posts
Every attempt is written to a local ledger first. Once a file has been tried on a platform and account, running it again only gives the next step and never sends it again. When a submission's outcome is unclear, CrossCast checks the platform instead of resubmitting. `vpub status` reads local records only and lists what's unfinished, with the exact next command.

### Resumes after interruptions
If an upload is interrupted, `vpub resume KEY` picks up the original task and finishes from media already stored or a draft the platform kept, where there is one. An attempt not yet submitted may need to upload again.

### Verified receipts
Every step leaves a receipt. A work is marked Verified only once it's read back from the platform's page or API; a queue, a sign-in link or a local receipt never counts as published. `vpub verify KEY` checks the work on its platform and never uploads.

> **This is 0.17.1 alpha.** All five platforms have real public posts on record, but some features haven't been tried on a real account; sign-ins expire, platforms may ask for verification at any time, and long unattended runs have not been validated. How far each version and feature has been tried is in the [guide](docs/GUIDE_EN.md#-what-it-does-and-how-far-each-part-has-been-tried) and the [validation record](docs/VALIDATION_EN.md).

## Before you start

- Use an AI assistant that can run commands on your computer, such as Codex or Claude Code. A chat-only window is not enough.
- In mainland China, you’ll need to find your own way to access YouTube, Instagram or X.
- X needs both a subscription and actual Media Studio access. Paying alone does not establish access.

## 🚀 Start with one message

**Send this to your AI assistant**, with your own file names and description. It installs itself and walks you through signing in:

```text
Please install https://github.com/whitecarp/publishops-crosscast
Run vpub doctor, and read the skill file it names.
Publish final.mp4 publicly to [my chosen platforms], with cover.jpg as the cover and titles and descriptions written for each platform.
Before the first publication on each platform, show the exact current plan and wait for my yes; a confirmation code is not my consent.
The video is in English, (was / wasn't) made with AI, and is about: (one sentence)
```

The first time on each platform, you scan the QR code or enter the code yourself. After that it publishes in the background.

[New to computers? Use this longer message](docs/GUIDE_EN.md#a-longer-prompt-for-beginners), including a first-release preview and safe feedback steps.

<details>
<summary>Or install it yourself in a terminal</summary>

```bash
pip install https://github.com/whitecarp/publishops-crosscast/archive/refs/heads/main.zip
vpub doctor              # see what this machine is missing
vpub capabilities        # the publishing routes that actually work here
vpub auth login douyin   # sign in once per platform
```

Requires Python 3.10–3.14 and Google Chrome. Windows is tested; macOS and Linux have not been verified yet. On Windows you can also run `install.ps1` from the repository. Full steps are in the [guide](docs/GUIDE_EN.md#-install).

</details>

## 🎬 What publishing one video looks like

> **You**: Publish final.mp4 publicly to all five platforms, and keep the titles casual.

```text
✍️  Copy      Simplified Chinese for Bilibili/Douyin, English for YouTube/Instagram/X; original first when translating
🖼️  Covers    Sized for each platform, with your original left alone
🧾  Plan      Where it goes, which account, and who can see it
🔁  Rehearse  Goes through the steps without posting anything
📮  Publish   Submits to each platform in the background, with every step in the ledger and a receipt
🔎  Read back Marked Verified only once it's found on the platform
```

> **AI assistant**: All five platforms are submitted. The ones I can already see on the platform are marked "Verified"; I'll update the ones still in review once they pass. Please change Instagram's cover to the portrait image on your phone.

<sub>An illustration, not a real publication record.</sub>

## ✨ What else it does for you

### ✍️ Copy for every platform
Your AI assistant writes titles, descriptions and tags; CrossCast checks them. Bilibili and Douyin use Simplified Chinese; YouTube, Instagram and X use English. When the video's language differs, keep the original first, then the translation. Chinese content on Bilibili and Douyin uses Simplified Chinese only.

### 🖼️ Covers that fit
A new file sized for each platform, with no cropping or stretching, and your original left alone. Douyin and Instagram need a portrait cover: your assistant can draw one, or it can be laid out from your image.

### 📮 Sign in once, then publish in the background
Where supported, schedule posts (except on Instagram), save drafts or stop at a preview, add chapters, and join collections or playlists at upload. Interrupted attempts can resume, but some may need another upload before submission.

### ✏️ Edit after posting
Change titles, descriptions, covers and chapters, depending on the platform. Works CrossCast didn't post can be edited too, once adopted.

### 🗑️ Delete one published post
Preview with `vpub delete RECEIPT_KEY --dry-run` and get a separate explicit yes for each post. Four browser routes (YouTube, Douyin, Instagram and X) are built and have been tried live, but none has yet confirmed a delete it made itself; Bilibili is unsupported. See the [guide](docs/GUIDE_EN.md#delete-one-published-post) for commands, approval and verification limits.

### 💬 Comments and messages
Read comments and reply only in the commenter's language, see @ mentions, send single direct messages, like and save, and pin, hide or delete comments. Each action covers only the one thing you asked for, and nothing is sent in bulk.

### 📊 Stats
See your works, views and engagement, and check several platforms at once for new comments and changes in stats. It can also tell you what's unfinished and what to do next.

### 🖥️ Local console
`vpub ui` opens a read-only console in your browser that listens on 127.0.0.1 only: the sign-in records each platform left on this computer, each video's receipt state on every platform with the next command to run, a preflight check as you write, and local settings — with dark/light theme switching, bilingual Chinese/English UI, and keyboard shortcuts (`1–4`, `R`). It never contacts a platform and never runs a command for you; to publish or retry, run the command it shows in your terminal.

<p align="center">
  <img src="assets/console-queue-en.png" alt="Screenshot of the CrossCast vpub ui release queue showing per-platform states and sample receipts" width="100%">
</p>

### 🎛️ Bilibili widgets
Add related-video cards, follow buttons, polls and ratings to your own Bilibili videos.

## 📺 Supported platforms

- **Bilibili**: scan a QR code with the Bilibili app
- **YouTube and Douyin**: sign in once in the Chrome window CrossCast opens
- **Instagram**: sign in the same way; covers change on your phone, and it can't schedule
- **X**: sign in the same way; the account must be subscribed and able to open Media Studio

TikTok is paused. What to know about each platform is in the [guide](docs/GUIDE_EN.md#-platform-support).

## 🧩 Open-source core and Pro add-on

Publishing and daily operations are all in the MIT-licensed core. Pro is a separately installed paid add-on (the guide calls it the paid add-on) that only adds the items listed here. You can't buy it yet, and nothing else needs it.

**Open-source core** (MIT, available now, with no model API key and no official platform API)

- **Publishing**: five platforms, read-back, scheduling, drafts, chapters, collections or playlists at upload, and an AI declaration
- **Copy and covers**: your AI assistant writes for each platform, and vpub checks the copy and fits the covers
- **After posting**: edits, adopting older works, works list and stats, scans with a short summary
- **Engagement**: comments and replies, managing a single comment, @ mentions, single direct messages, likes and saves
- **Collections and playlists**: create, change, add and remove works (reordering aside)
- **Bilibili widgets**: related video, follow, poll and rating
- **Safety and recovery**: guardrails, the ledger and receipts, `vpub status` and `vpub resume`
- **Local console**: `vpub ui`, read-only, for local sign-in records, the release queue and receipts

**Pro add-on** (paid, not on sale yet, installed separately)

- Official API routes for YouTube, X and Instagram
- Operations report (`vpub report`)
- Complete reads (`vpub read-all`)
- Email reminders (Gmail only, off by default)
- Playlist reordering
- YouTube's held-for-review comment queue
- Planned, not built yet: cloud rule hot-updates, so new rules for a redesigned platform page arrive sooner

Pro isn't on sale, so there's no purchase link here; new versions appear under [releases](https://github.com/whitecarp/publishops-crosscast/releases). The full list is in the [guide](docs/GUIDE_EN.md#-free-and-paid). Separately, your AI assistant subscription and an X subscription (publishing needs Media Studio) are charged by those companies, and this project doesn't promise free or unlimited use.

## 🗺️ How it works on your computer

1. **You and your AI assistant**: you say one sentence. An assistant that can run local commands, such as Codex or Claude Code, writes the copy, prepares the covers and runs vpub for you.
2. **vpub, the command-line tool on your computer**: guardrails set usage limits and stop everything on a verification request, risk check or rate limit; the ledger records every attempt first, so the same file isn't sent twice; receipts keep evidence for every step, and only a read-back counts as verified.
3. **Publishing routes**: the open-source core uses local routes. Bilibili goes through the included bili-cli; YouTube, Douyin, Instagram and X go through your own dedicated Chrome, driven by vpub in the background, and you sign in yourself on the official pages. Pro adds official API routes for YouTube, X and Instagram.
4. **Platforms**: Bilibili, YouTube, Douyin, Instagram and X review and publish. vpub reads the work back from the platform and marks it verified only once it's found.

## 🔬 The evidence is public

- [Validation record](docs/VALIDATION_EN.md): what each version tried on real accounts and how it went, including what failed or couldn't be confirmed
- [Upload-route research](docs/RESEARCH_EN.md): each platform's official API requirements and limits, and why the default routes were chosen, with official sources
- **Archived dataset**: a reproducible engineering dataset is archived on Zenodo; please cite it by its DOI, [10.5281/zenodo.24758398](https://doi.org/10.5281/zenodo.24758398)
- [Local audit export](docs/AUDIT_SCHEMA.md): `vpub audit export --out public-audit.json` exports redacted local records only, without opening a browser or contacting a platform, and the same records always give the same file
- Open-source code and tests: MIT licensed; the tests use fake platforms and local pages, never real accounts

## 🛡️ Safety rails

It's your own account, so these are on by default:

- ⏱️ **Limits**: daily caps on replies, messages and likes, no repeating the same words to one person, and an AI label
- 🛑 **Stops on a warning**: if a platform asks for verification, or shows a risk check or rate limit, every platform stops until you've dealt with it
- 🔁 **No blind retries**: an unclear submission is checked on the platform, not automatically submitted again
- 🔑 **You do the signing in**: never paste cookies, passwords or codes into a chat
- 🖼️ **Originals untouched**: covers are saved as new files, and your video and image stay as they are

## ❓ FAQ

<details>
<summary>Do I have to approve each release?</summary>

Before the first publication on each platform in this local data folder, the assistant shows the exact current plan and stops until you say publish. This counts platforms, not first use of each account or channel. Later requests on that platform follow your instructions; saved show-first or a requested preview means waiting for your approval each time. When review is required, the current `--confirm CODE` must be paired with a separate `--person-approved`. The code alone is not consent, and the flag is only the caller's attestation: software cannot prove you said yes. Changes to content, accounts, platforms, audience or scope still need confirmation. Preferences are not standing authorization to publish.

</details>

<details>
<summary>Could the same video be posted twice?</summary>

Not automatically. Every attempt is written to a local ledger first: once a file has been tried on a platform and account, running it again only gives the next command, such as `vpub verify KEY` to read it back or `vpub resume KEY` to finish it. When a submission's outcome is unclear, CrossCast checks the platform and doesn't resubmit. A record that only saved a draft or stopped at a preview, with nothing pressed, doesn't block a later real release.

</details>

<details>
<summary>What if an upload breaks off halfway?</summary>

Run `vpub resume KEY` to pick up the original task: X continues from the media already stored in Studio, YouTube's free route and Douyin go back to the draft the upload left, and Pro's YouTube API route resumes the same upload session. Instagram keeps nothing until Share is pressed, so an attempt that stopped before that starts over, and where no usable draft or media exists the video uploads again. A submission with an unclear outcome is never pressed again automatically.

</details>

<details>
<summary>Could my account get banned?</summary>

Automation always carries risk. CrossCast limits its use by default and stops on a verification request, risk check or rate limit until you've dealt with it. A platform may also treat its dedicated browser as a new device and ask you to verify who you are, which you do yourself on the official page.

</details>

<details>
<summary>Is it ready for real releases?</summary>

This is 0.17.1 alpha, still in testing. Sign-ins expire, platforms may ask for verification at any time, and long unattended runs have not been validated. The first time, you can have your assistant rehearse first and check the plan before posting.

</details>

More questions are in the [guide](docs/GUIDE_EN.md#-faq).

## 📚 Docs

This repo focuses on refining the software itself. Where the project came from, with research and production records, is in [agentic-work-lab](https://github.com/whitecarp/agentic-work-lab).

- [Guide](docs/GUIDE_EN.md): how far each feature has been tried, what to know about each platform, installing and the manual flow
- [Features](docs/FEATURES_EN.md): what each platform supports and how
- [Validation record](docs/VALIDATION_EN.md): real publications and test results for each version
- [Upload-route research](docs/RESEARCH_EN.md): why the defaults use each platform's own website, with official sources
- [Website](https://whitecarp.github.io/publishops-crosscast/?lang=en)
- [Report a problem](https://github.com/whitecarp/publishops-crosscast/issues): remove account details and private information first

Credits: [agentic-work-lab](https://github.com/whitecarp/agentic-work-lab) (development origin) · [bili-cli](https://github.com/kukemc/bili-cli) (Bilibili features; its code is included). Third-party licenses are listed in [NOTICE](NOTICE.md). CrossCast is released under the [MIT License](LICENSE) as an independent integration tool, not an official product of any video platform.
