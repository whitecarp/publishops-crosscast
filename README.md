<div align="center">

<img src="assets/hero.svg" alt="概念示意，不是真实发布记录：一句话经 AI 助手和你电脑上的 vpub 分到五个平台，Bilibili 和 YouTube 已核验，抖音已提交待核验，Instagram 发布中，X 排队中" width="100%">

<br>

<a href="https://github.com/whitecarp/publishops-crosscast/releases"><img src="https://img.shields.io/badge/version-0.17.1%20alpha-f59e0b" alt="版本 0.17.1 alpha"></a> <img src="https://img.shields.io/badge/python-3.10%E2%80%933.14-3776ab" alt="Python 3.10–3.14"> <img src="https://img.shields.io/badge/Windows-%E5%B7%B2%E5%AE%9E%E6%B5%8B-555" alt="Windows 已实测"> <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-17213a" alt="MIT 许可证"></a>

**简体中文** | [繁體中文](README_ZH_TW.md) | [English](README_EN.md)

</div>

## 💡 这是什么

做完一条视频，还要给每个平台写标题、改封面、一个个上传。**CrossCast 让你的 AI 助手替你做完这些**：你说一句，它为 B站、YouTube、抖音、Instagram 和 X 各写一版文案、配好封面，再由你电脑上的 vpub 逐个平台提交。发完之后，改稿、回评论、看数据也能交给它。

> 🎬 五个平台 · 🤖 Codex、Claude Code 都能用 · 🔑 不用另配 API Key · 🛡️ 默认带护栏 · 🆓 开源核心免费

<p align="center">
  <img src="assets/console-dashboard-zh.png" alt="CrossCast vpub ui 本机控制台概览界面截图（展示演示记录，非真实发布数据）" width="100%">
  <br>
  <sub><code>vpub ui</code> 本机只读控制台实机截图（演示数据，支持浅 / 深色切换与中英双语）。</sub>
</p>

## 🧾 一句话之后，这四件事有人管

### 一句话发全平台
你说一句，AI 助手按平台写好标题和简介、配好封面，vpub 只发到你选的平台。不会因为某个平台已登录，就顺手把它加进来。`vpub go final-crosscast` 发布准备好的文件夹：配封面、检查、发出并读回。

### 幂等防重发
每次尝试先记进本地账本。同一个文件在同一平台、同一账号上试过，再运行只会给出下一步，不会再发一遍；提交结果不明时，去平台上核对，不自动重新提交。`vpub status` 只读本地记录，列出没做完的事和下一步的确切命令。

### 断点续传
上传途中断了，`vpub resume KEY` 接着原来的任务走：能用上已存好的素材或平台留下的草稿，就从那里接着完成。还没提交的尝试，有时需要重新上传。

### 回执核验
每一步都留下回执。只有在平台页面或 API 上读回到作品，才标为“已核验”；排队、登录链接和本地回执都不算发布成功。`vpub verify KEY` 到平台上核对作品，不会上传。

> **当前是 0.17.1 alpha。** 五个平台都有真实公开发布记录，但有些功能还没在真实账号上试过；登录会过期，平台也可能临时要求验证，长时间无人值守还没验收。各版本、各功能试到哪一步见[使用说明](docs/GUIDE.md#-能做什么试到哪一步)和[验证记录](docs/VALIDATION.md)。

## 开始之前

- 使用能在你电脑上运行命令的 AI 助手，如 Codex 或 Claude Code；只有聊天功能的窗口不够。
- 在中国大陆使用 YouTube、Instagram 或 X，需要自己想办法哦。
- X 需要订阅，且账号确实能进入 Media Studio；仅付费不保证可用。

## 🚀 一句话开始

**把下面这段话发给你的 AI 助手**，把文件名和内容换成你的，它会自己装好，再带你登录：

```text
请安装 https://github.com/whitecarp/publishops-crosscast
运行 vpub doctor，读取它给出的 skill 文件。
把 final.mp4 公开发布到[我选择的平台]，封面用 cover.jpg，标题和简介按平台来写。
每个平台首次发布前，先展示当前方案并等我明确同意；不要把确认码当成我的同意。
这条视频是中文的，（有/没有）用 AI 制作，讲的是：（用一句话说说）
```

每个平台第一次都要你自己扫码或输入验证码登录一次，之后就在后台发布。

[不熟悉电脑？复制这段更完整的新手提示词](docs/GUIDE.md#新手完整提示词)，里面有首次预览和安全反馈步骤。

<details>
<summary>或者自己在终端里装</summary>

```bash
pip install https://github.com/whitecarp/publishops-crosscast/archive/refs/heads/main.zip
vpub doctor              # 检查本机缺什么
vpub capabilities        # 本机实际能走哪些发布路线
vpub auth login douyin   # 每个平台登录一次
```

需要 Python 3.10–3.14 和 Google Chrome。Windows 已实测，macOS 和 Linux 尚未验收。Windows 也可以用仓库里的 `install.ps1`。完整步骤见[使用说明](docs/GUIDE.md#-安装)。

</details>

## 🎬 发一条视频是什么样

> **你**：把 final.mp4 公开发到这五个平台，标题口语一点。

```text
✍️  写文案    B站、抖音用简体中文，YouTube、Instagram、X 用英文；需翻译时原文在前
🖼️  配封面    按每个平台的尺寸配好，原图不动
🧾  出方案    发到哪、用哪个账号、谁能看，都列清楚
🔁  先预演    走一遍流程，不会真的发布
📮  发出去    后台一个个平台提交，每一步记进账本、留下回执
🔎  读回来    在平台上看到作品，才标为“已核验”
```

> **AI 助手**：五个平台都提交好了。已经在平台上看到作品的标成“已核验”，还在审核的，通过后我再更新。Instagram 的封面请在手机上换成那张竖版图。

<sub>流程示意，不是真实发布记录。</sub>

## ✨ 它还能帮你做什么

### ✍️ 写好每个平台的文案
标题、简介和标签由你的 AI 助手写，CrossCast 检查。B站、抖音用简体中文，YouTube、Instagram、X 用英文；视频语言不同时，先保留原文，再附译文。中文内容在 B站、抖音只用简体。

### 🖼️ 配好封面
按每个平台的尺寸另存一份，不裁切、不拉伸，也不碰原图。抖音和 Instagram 要竖版封面，可以让 AI 助手画一张，也可以从原图重新排版。

### 📮 登录一次，之后后台发布
按平台支持定时发布（Instagram 除外）、存草稿或停在预览、带章节，上传时加入合集或播放列表。中断后可以恢复，但尚未提交的尝试可能需要重新上传。

### ✏️ 发完还能改
改标题、简介、封面和章节，各平台不一样。不是 CrossCast 发的旧作品，认领后也能改。

### 🗑️ 删除一条已发布作品
删除前用 `vpub delete RECEIPT_KEY --dry-run` 预览，并逐条取得用户明确同意。YouTube、抖音、Instagram、X 四条浏览器路线已实现，也都在真实账号上试过，但 CrossCast 还没有一次自己删掉作品并确认删除成功；B站不支持。命令、批准与验证限制见[指南](docs/GUIDE.md#删除一条已发布作品)。

### 💬 回评论和私信
读评论、只用评论者的语言回复，看 @ 提醒，发单条私信，点赞和收藏，还能置顶、隐藏或删除评论。每次只做你说的那一条，不群发。

### 📊 看数据
看作品列表、播放和互动，也能一次看多个平台的新评论和数据变化。还能告诉你哪些事没做完、下一步做什么。

### 🖥️ 本机控制台
`vpub ui` 在浏览器里打开一个只读的本机控制台，只监听 127.0.0.1：各平台在本机留下的登录记录、每条视频在各平台的回执状态和下一步命令、边写边查的预检，以及本机设置；支持浅 / 深色主题切换、中英双语和键盘快捷键（`1–4` / `R`）。它不连接任何平台，也不替你运行命令；要发布或重试，仍在命令行里运行它给出的命令。

<p align="center">
  <img src="assets/console-queue-zh.png" alt="CrossCast vpub ui 发布队列与状态回执界面截图（展示演示记录）" width="100%">
</p>

### 🎛️ B站互动组件
给自己的 B站视频加关联视频、关注按钮、投票和评分。

## 📺 支持的平台

- **B站**：用 B站 App 扫码登录
- **YouTube、抖音**：在 CrossCast 打开的 Chrome 窗口里登录一次
- **Instagram**：同样登录一次；封面要在手机上改，不能定时发布
- **X**：同样登录一次；账号需要已订阅，并能进入 Media Studio

TikTok 暂停支持。注意事项见[使用说明](docs/GUIDE.md#-平台支持)。

## 🧩 开源核心与 Pro 附加组件

发布和日常运营都在 MIT 开源的核心里。Pro 是单独安装的付费附加组件（使用说明里叫“付费附加组件”），只多出下面列出的几项；现在还买不到，其他功能也都不需要它。

**开源核心**（MIT，现在就能用；不需要模型 API Key，也不需要平台的官方 API）

- **发布**：五个平台，读回核验，定时、草稿、章节，上传时加入合集或播放列表，AI 声明
- **文案和封面**：AI 助手为每个平台写文案，vpub 检查并适配封面
- **发布之后**：修改作品，认领旧作品，作品列表和数据，巡检和简短摘要
- **互动**：评论和回复，单条评论管理，@ 提醒，单条私信，点赞和收藏
- **合集和播放列表**：创建、修改、增删作品（调整顺序除外）
- **B站互动组件**：关联视频、关注、投票和评分
- **安全和恢复**：护栏、账本和回执，`vpub status` 和 `vpub resume`
- **本机控制台**：`vpub ui`，只读，看本机登录记录、发布队列和回执

**Pro 附加组件**（付费，还没开售，单独安装）

- YouTube、X 和 Instagram 的官方 API 路线
- 运营报告（`vpub report`）
- 完整读取（`vpub read-all`）
- 邮件提醒（只支持 Gmail，默认关闭）
- 播放列表调整顺序
- YouTube 待审核评论队列
- 计划中，还没有做出来：云端规则热更新，平台网页改版后更快拿到新的适配规则

Pro 还没开售，这里也没有购买链接；新版本见[版本发布](https://github.com/whitecarp/publishops-crosscast/releases)。完整清单见[使用说明](docs/GUIDE.md#-免费与付费)。另外，你的 AI 助手订阅和 X 的订阅（发布要用 Media Studio）由各自的公司收费，本项目不承诺免费或无限使用。

## 🗺️ 在你的电脑上，它是这样工作的

1. **你和 AI 助手**：你说一句话。Codex、Claude Code 这类能运行本机命令的助手写文案、配封面，替你运行 vpub。
2. **vpub，你电脑上的命令行**：护栏管用量上限，碰到验证、风控或限流就停；账本先记下每次尝试，同一个文件不重发；回执给每一步留证据，读回才算核验。
3. **发布路线**：开源核心走本机路线，B站用内置的 bili-cli，YouTube、抖音、Instagram、X 由 vpub 在后台操作你自己的专用 Chrome，登录由你在官方页面完成。Pro 另有 YouTube、X 和 Instagram 的官方 API 路线。
4. **平台**：B站、YouTube、抖音、Instagram 和 X 负责审核和公开；vpub 去平台上读回作品，看到了才标为已核验。

## 🔬 依据都公开

- [验证记录](docs/VALIDATION.md)：每个版本在真实账号上试了什么、结果如何，没确认的和失败的也写在里面
- [上传方式研究](docs/RESEARCH.md)（繁体中文）：各平台官方 API 的前提和限制，以及默认路线为什么这样选，附官方来源
- **存档数据集**：可复现的工程数据集已存档于 Zenodo，引用时请使用 DOI [10.5281/zenodo.24758398](https://doi.org/10.5281/zenodo.24758398)
- [本地审计导出](docs/AUDIT_SCHEMA.md)：`vpub audit export --out public-audit.json` 只导出脱敏的本地记录，不打开浏览器，也不访问平台；同样的记录，导出的文件也一样
- 开源代码和测试：MIT 许可，测试只用假平台和本地页面，不连接真实账号

## 🛡️ 安全护栏

用的是你自己的账号，所以默认都开着：

- ⏱️ **有上限**：回复、私信和点赞都有每日上限，不对同一个人重复相同的话，并标注 AI
- 🛑 **碰到风控就停**：平台要求验证、风控或限流时，所有平台都停下，等你处理
- 🔁 **不盲目重发**：提交结果不明时去平台上核对，不自动重新提交
- 🔑 **登录你自己来**：不要把 Cookie、密码或验证码发进对话
- 🖼️ **原素材不动**：封面另存为新文件，原视频和原图保持原样

## ❓ 常见问题

<details>
<summary>发布前还要我再确认吗？</summary>

当前本地数据目录里，每个平台首次正式发布前，助手都要展示当前方案并停下来，等你说“发”。这按平台判断，不跟踪账号或频道是否首次使用。该平台后续按你的发布指令执行；保存了“每次先给我看”或临时要求预览时，每次都要等你同意。需要审核时，当前 `--confirm CODE` 必须与单独的 `--person-approved` 一起使用；确认码本身不代表同意，参数也只是调用者的声明，软件无法证明你真的说过“可以”。内容、账号、平台、受众或范围改变，仍需确认。偏好不等于长期发布授权。

</details>

<details>
<summary>同一条视频会不会被发两次？</summary>

不会自动再发。每次尝试都先记进本地账本：同一个文件在同一平台、同一账号上已经试过，再运行只会给出下一步的命令，例如用 `vpub verify KEY` 读回核对，或用 `vpub resume KEY` 接着完成。提交结果不明时，CrossCast 去平台上核对，不会重新提交。只存了草稿或停在预览、还没按下发布的记录，不会挡住之后的正式发布。

</details>

<details>
<summary>上传到一半断了怎么办？</summary>

用 `vpub resume KEY` 接着原来的任务：X 接着已经存好的 Studio 素材，YouTube 免费路线和抖音回到上传留下的草稿，Pro 的 YouTube API 路线从同一个上传会话续传。Instagram 在按下分享前不会留下任何内容，停在那之前的尝试会从头开始；没有可用的草稿或素材时，也会重新上传。结果不明的提交不会被自动再按一次。

</details>

<details>
<summary>会不会被封号？</summary>

自动化总有风险。CrossCast 默认限制用量，碰到验证、风控或限流就停下，等你处理。平台也可能把它的专用浏览器当成新设备，要求你验证身份，这要你自己在官方页面完成。

</details>

<details>
<summary>现在能放心用于正式发布吗？</summary>

当前是 0.17.1 alpha，还在测试阶段。登录会过期，平台也可能临时要求验证，长时间无人值守还没验收。第一次用时，可以让 AI 助手先预演一遍，看过方案再正式发布。

</details>

更多问题见[使用说明](docs/GUIDE.md#-常见问题)。

## 📚 文档

这个仓库专注于打磨软件本身。项目的来历、研究和制作记录见 [agentic-work-lab](https://github.com/whitecarp/agentic-work-lab)。

- [使用说明](docs/GUIDE.md)：每个功能试到哪一步、平台注意事项、安装步骤
- [功能范围](docs/FEATURES.md)：各平台能做什么
- [验证记录](docs/VALIDATION.md)：每个版本的真实测试结果
- [上传方式研究](docs/RESEARCH.md)：为什么默认走官方网页，附官方来源
- [在线介绍](https://whitecarp.github.io/publishops-crosscast/)
- [报告问题](https://github.com/whitecarp/publishops-crosscast/issues)：请先移除账号与私密信息

来源鸣谢：[agentic-work-lab](https://github.com/whitecarp/agentic-work-lab)（开发来源）· [bili-cli](https://github.com/kukemc/bili-cli)（Bilibili 功能，其代码已包含在内）。第三方授权详见 [NOTICE](NOTICE.md)。CrossCast 以 [MIT 许可证](LICENSE) 发布，是独立整合工具，并非任何视频平台的官方产品。
