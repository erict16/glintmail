<p align="center"><img src="app/logo.png" width="108" alt="Glintmail 图标"></p>

<h1 align="center">Glintmail</h1>

<p align="center"><b>让 AI 助手真正用得上的邮件软件。</b><br>Mac / Windows 本地优先桌面端 + 命令行：让 Claude Code、Codex 等 AI 助手安全地搜邮件、读往来、写草稿，你拍板再发。</p>

<p align="center">支持腾讯企业邮箱、QQ 邮箱、163 邮箱、Gmail、iCloud、Fastmail 及所有标准 IMAP 邮箱。</p>

<p align="center">
  <a href="https://github.com/erict16/glintmail/releases/latest"><img src="https://img.shields.io/github/v/release/erict16/glintmail" alt="最新版本"></a>
  <a href="https://github.com/erict16/glintmail/actions/workflows/build.yml"><img src="https://img.shields.io/github/actions/workflow/status/erict16/glintmail/build.yml?label=tests" alt="测试"></a>
  <a href="https://pypi.org/project/glintmail/"><img src="https://img.shields.io/pypi/v/glintmail?label=pypi" alt="PyPI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/erict16/glintmail" alt="MIT 许可"></a>
</p>

<p align="center">
  <a href="https://github.com/erict16/glintmail/releases/latest/download/glintmail-mac.dmg"><b>下载 Mac 版</b></a> ·
  <a href="https://github.com/erict16/glintmail/releases/latest/download/glintmail-windows-x64-setup.exe"><b>下载 Windows 版</b></a> ·
  <a href="#只装命令行不装-app"><b>仅装命令行</b></a> ·
  <a href="https://erict16.github.io/glintmail/zh/"><b>官网</b></a> ·
  <a href="README.md"><b>English</b></a>
</p>

<p align="center"><img src="docs/demo.gif" width="860" alt="你在聊天窗口里让 AI 助手回邮件，它通过 glintmail 搜邮件并起草回复，你在桌面端审阅后确认发送，本地搜索边打字边出结果"></p>

## 为什么做 Glintmail

- **原生面向 AI Agent。** 内置 `glintmail` 命令行，Claude Code、Codex 等任何能跑命令的 AI 都能直接接管搜索、读整串往来、下附件和写草稿。所有待发邮件先落草稿箱并自动质检，未经你确认绝不发出。
- **毫秒级本地搜索。** 本地 SQLite 全文索引，按人名、订单号、正文片段或附件名边打边出，完美支持中文/日文/韩文，断网也能搜。彻底解决腾讯企业邮箱等服务端搜索失效的问题。
- **零中转、零云端。** 只直连你自己的 IMAP/SMTP 服务器，没有第三方中转服务器，不收任何数据。密码只存在系统钥匙串 / Windows 凭据管理器里。
- **防发错护栏。** 写了“见附件”却忘了挂文件、漏写主题、正文还留着 `[姓名]` 占位符，发送前自动拦截；发出后最长 30 秒内可撤回，并支持定时发送。
- **中文邮件不乱码。** 针对老旧企业邮件系统发来的中文发件人、中文附件名做了专门兼容。
- **真正免费开源。** MIT 许可，无广告、无订阅、不用注册额外账号。

## AI Agent 怎么用 Glintmail

`glintmail` 命令行拥有与桌面端一致的能力，并内置严格的发信安全护栏：

```console
你    › 回复 Jane，把签好字的报价单附上。
助手  $ glintmail search Jane quote --json
助手  $ glintmail thread inbox:312 --full --new --json
助手  $ glintmail draft --reply inbox:312 --body reply.html --attach Quote.pdf
助手  › 草稿已存进草稿箱并通过检查，要发吗？
你    › 发吧。
助手  $ glintmail send drafts:14 --yes
```

每一封外发邮件都会先保存为草稿并经过 `glintmail check` 校验；`send` 没有 `--yes` 会直接拒绝执行，且内置防重发保护，同一封草稿绝不会发两次。你也可以随时在桌面端打开草稿，亲手点发送。

完整命令说明见 **[命令行文档](docs/command-line.md)**（英文）。

## 两分钟上手

1. **下载安装。** 前往 [Releases](https://github.com/erict16/glintmail/releases/latest) 获取最新版：
   - **Mac（Apple Silicon）：** `glintmail-mac.dmg`，或用 Homebrew 安装（自动带 `glintmail` 命令）：
     ```sh
     brew tap erict16/tap
     brew install --cask glintmail
     ```
   - **Windows 10 / 11：** `glintmail-windows-x64-setup.exe`（无需管理员权限，后续应用内自动更新）
2. **首次打开。** 尚未购买苹果/微软商业代码签名，首次打开系统会提示一次：
   - **Mac：** 打开 **系统设置 → 隐私与安全性**，滑到底部点 **仍要打开**。
   - **Windows：** 点 **更多信息** → **仍要运行**。
3. **登录邮箱。** 输入邮箱地址和客户端密码即可。腾讯企业邮箱、QQ、163、Gmail、iCloud、Fastmail、Google Workspace、阿里/网易企业邮箱均自动识别服务器设置。腾讯企业邮箱用户可参考 [配置指南](https://erict16.github.io/glintmail/zh/exmail/)。

桌面端已内置命令行，打开 **设置 → 命令行 → 安装** 即可一键启用。

> **填哪个密码？** 多数邮箱要求使用专用密码而非网页登录密码：腾讯企业邮箱叫「客户端专用密码」，QQ / 163 叫「授权码」，Gmail / iCloud / Fastmail 叫「应用专用密码」，在邮箱网页版设置中生成即可。

### 只装命令行（不装 App）

可在 macOS、Linux 或 Windows 服务器上纯命令行运行（需 Python 3.10+）：

**Mac / Linux：**
```sh
curl -fsSL https://erict16.github.io/glintmail/install.sh | sh
```

**Windows（PowerShell）：**
```powershell
irm https://erict16.github.io/glintmail/install.ps1 | iex
```

初始化登录并同步本地索引：
```sh
glintmail setup
glintmail sync
```

`setup` 会自动识别服务器、测试连通性，并将密码安全存入系统密码库。更新时重新运行同一条安装命令即可。也支持 `pipx install glintmail`（[PyPI](https://pypi.org/project/glintmail/)）或 `brew install erict16/tap/glintmail`。

### 之前用 Ragdoll Mail？

Glintmail 就是改了名的 Ragdoll Mail，什么都不用搬：

- **软件会自己更新**：Ragdoll Mail 0.15.0 像平常一样点更新即可。Mac 上第一次退出后，“应用程序”里的名字会变成 Glintmail。
- **设置、邮件索引和保存的密码都原地保留**（`~/.config/ragdoll-mail`、`~/.local/share/ragdoll-mail`、钥匙串里的 `ragdoll-mail`），`RAGDOLL_*` 环境变量照样有效。
- **命令改叫 `glintmail`**。旧的 `ragdoll` 命令还能继续用，读的是同一份数据。PyPI 包改名为 [`glintmail`](https://pypi.org/project/glintmail/)（原 `ragdoll-mail`）；用 Homebrew 的话，`brew upgrade` 会自动换过来。

## 顺手的日常体验

- **清晰阅读：** 整串往来排在一页，最新置顶、旧引用自动折叠；支持图片灯箱放大、一键保存全部附件、会议邀请卡片和一键退订。
- **精准查找：** `⌘K` / `Ctrl+K` 随时全局搜索，支持 `from:张三`、`is:unread`、`has:attachment`、`in:sent`、`since:2026-11-01` 以及 `-广告` 排除词。
- **标签分类：** 按 `L` 给任意邮件贴彩色标签，也能把邮件拖到标签上，用 `label:报价` 查找。标签存在本机索引里，所以在任何邮箱都能用（Outlook、163、企业邮箱也行），命令行也看得到：`glintmail label ID --add 报价`。
- **安心写信：** 富文本排版、自动附带签名、完整保留原邮件图文、发前防错拦截、30 秒撤回、定时发送。
- **轻量高效：** 全套文件夹管理与批量操作、深浅双色主题、8 种界面语言、全键盘快捷键（按 `?` 查看）。

<table>
<tr>
<td><img src="docs/hero-zh.png" alt="Glintmail 收件箱与邮件阅读"></td>
<td><img src="docs/search-zh.png" alt="Glintmail 毫秒级本地搜索"></td>
</tr>
<tr>
<td><img src="docs/compose-zh.png" alt="Glintmail 写信与签名"></td>
<td><img src="docs/hero-dark-zh.png" alt="Glintmail 深色模式"></td>
</tr>
</table>

## 和其他邮件软件对比

|  | **Glintmail** | 苹果“邮件” | 新版 Outlook | Thunderbird | Foxmail | Spark |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| 价格 | 免费 | 免费 | 广告或付费 | 免费 | 免费 | 免费版 / Pro 收费 |
| Mac & Windows | 都有 | 仅 Mac | 都有 | 都有 | 都有 | 都有 |
| 直连你自己的邮箱服务器 | ✅ | ✅ | 会在微软云端留副本 | ✅ | ✅ | 经由 Spark 服务器中转 |
| 开源可审计 | ✅ | 否 | 否 | ✅ | 否 | 否 |
| 原生 CLI 供你自己的 AI Agent 调用 | ✅ | 否 | 否 | 否 | 否 | 仅内置付费 AI |
| 手机版 | 无 | ✅ | ✅ | 安卓 | 无 | ✅ |
| 单窗口多邮箱 | 暂未 | ✅ | ✅ | ✅ | ✅ | ✅ |

**Glintmail 强在哪：** AI Agent 工作流、本地瞬时搜索、严格隐私、发前防错和中文/企业邮箱兼容。它基于标准 IMAP 同步，不会改动你邮箱里的任何结构，可以放心和手机或其它客户端并行使用。

<sub>依据各产品公开信息整理（2026 年 11 月）。如有过时欢迎 [提 Issue](https://github.com/erict16/glintmail/issues) 指正。</sub>

## 隐私

- **没有 Glintmail 服务器。** App 和命令行直接通过 TLS 连接你的 IMAP / SMTP 服务器，并校验证书。无需注册，没有统计，没有追踪。
- **密码只存在系统钥匙串里：** macOS 钥匙串、Windows 凭据管理器或 Linux keyring，不会写进配置文件或日志。
- **邮件留在你的电脑上，** 放在一个只有你能打开的文件夹里（`~/.local/share/glintmail`；Mac 和 Linux 上设为仅本人可读，Windows 上在你自己的用户目录里）：搜索索引、缓存的邮件和草稿。打开 FileVault 或 BitLocker 即可整盘加密；这个文件夹只是服务器的副本，删掉也不会丢服务器上的东西。
- **邮件内容被锁住：** HTML 邮件里的脚本一律不执行，有严格的内容安全策略；网络图片默认不加载，追踪像素无法得知你已读。
- **AI 只能写草稿，发信只有你能做。** 命令行保存并检查草稿；发送必须在 App 里确认，或你亲自输入 `--yes`。

## 常见问题

**腾讯企业邮箱的搜索真的能用吗？**
能。我们实测过一个 6,442 封邮件的真实企业邮箱，服务端自带搜索无论搜什么词都会返回 4,988 封。Glintmail 直接查本地 SQLite 索引，0.1 秒内只返回真正命中的结果。

**邮件和密码安全吗？**
邮件只存在于你的电脑和你自己的邮箱服务器，没有任何第三方中转。密码存入系统密码库（Mac 钥匙串 / Windows 凭据管理器 / Linux 密钥环），绝不落盘明文。

**可以先体验再决定是否登录自己的邮箱吗？**
可以。克隆仓库后运行 `python glintmail.py app --demo`，会打开一个本地模拟邮箱，不会对外发送任何内容。

## 参与贡献 & 许可

遇到问题或想贡献代码/翻译，欢迎 [提交 Issue](https://github.com/erict16/glintmail/issues) 或查看 [CONTRIBUTING.md](CONTRIBUTING.md)。

MIT 开源许可。界面图标来自 [Lucide](https://lucide.dev)（ISC）；文件类型图标来自 [Material Design Icons](https://pictogrammers.com/library/mdi/)（Apache-2.0）。
