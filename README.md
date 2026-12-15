# 每日英语精读陪练

**Daily English Reading Coach** · [English](README.en.md) · [报告图解](docs/gallery.md) · [使用指南](docs/guide.md) · [路线图](ROADMAP.md) · [v1.2.1](CHANGELOG.md) · [MIT](LICENSE)

对 Agent 说一句 **「今日精读」**，它会结合你的阅读历史，从 5–8 篇英文材料里选出一篇，带你读懂作者如何论证，再用几道题检验理解。你可以直接在会话里读，也可以把带目录的 HTML 报告留到明天复习。

我做这个 Skill 的灵感来自 LearnAndRecord。自己找外刊时，我总会点开熟悉的题材。换成 AI 选文，又容易连续几天读到同一家网站。于是我把「最近读过什么」写进本地账本，让它真正影响下一次选文。现在我用 WorkBuddy 的定时任务，每天收到一期精读。[小红书原帖](https://xhslink.com/o/ATPT4PqZ6bB)

![报告中的长难句解析，左侧目录定位到 3.8，右侧逐句标出主干、修饰成分、逻辑和译文](docs/images/05.png)

*图为 v1.2.0 的一期报告。想看这篇文章为什么入选？从[候选清单和自检表](docs/gallery.md)开始。*

## 快速开始

适合已经能通读英文长文、想进一步拆解评论、学术随笔或研究报告的读者。项目以雅思阅读 7.5 向 8–9 进阶为选材参考，分数只表示难度目标，不提供官方测评或提分预测。

需要一个能加载 Skill、联网检索、执行 Python 3.9+ 和读写本地文件的 Agent。三个辅助脚本只用 Python 标准库。文章检索、讲解和报告生成由 Agent 完成。

### WorkBuddy

1. 在仓库的 **Releases** 下载附件 `daily-english-reading-coach-1.2.1.zip`。如果只有源码，在解压后的仓库根目录运行 `python3 tools/package.py`，安装包会写入 `dist/`。
2. 打开 **技能 → 添加技能 → 上传技能**，选择上一步的安装包。GitHub 的 **Source code (zip)** 包含整个仓库，需要先解压再打包。[WorkBuddy 技能说明](https://www.codebuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/Skills-Market)
3. 开启新会话，发送「今日精读」。首次使用先手动跑一期，确认能打开 HTML，再按需[设置每日任务](docs/guide.md)。

### Codex

下载并解压源码，把 [skills/daily-english-reading-coach](skills/daily-english-reading-coach) 整个目录放到 `~/.agents/skills/` 下。macOS 或 Linux 首次安装可在仓库根目录运行以下命令，已有同名目录时会停止复制。

```bash
mkdir -p "$HOME/.agents/skills"
test ! -e "$HOME/.agents/skills/daily-english-reading-coach" &&
  cp -R skills/daily-english-reading-coach "$HOME/.agents/skills/"
```

在 Codex CLI 中输入 `$daily-english-reading-coach 今日精读`。仅在单个项目使用时，可把技能目录放进该项目的 `.agents/skills/`。[Codex 本地技能说明](https://learn.chatgpt.com/docs/build-skills)

## 第一次可以这样用

| 你想练什么 | 发给 Agent 的话 |
| --- | --- |
| 选一篇新文章 | 今日精读。最近读了很多科技评论，今天想换个领域。 |
| 读手头的长文 | 精读我贴在下一条消息里的文章。请指出作者从哪句话开始回应反方。 |
| 检查自己是否读懂 | 第 2 题我认为作者支持这个提议。请结合原文里的转折词，检查我的理解。 |
| 调整下一期 | 这篇词汇不难，最难的是多层插入语。下期保持选文难度，多拆一句这种结构。 |

### 一句长句，怎么拆？

> What the survey failed to capture, despite its unusually large sample, was how often residents chose to walk when the last bus left early.

这句为演示自拟。先拿掉让步插入语 *despite its unusually large sample*，整句只剩 **What the survey failed to capture was how often …**。主语是整个 *what* 从句，*was* 后面才是调查漏掉的内容。

**试着回答**　作者质疑的是样本量，还是调查问了什么？

<details>
<summary>展开核对答案和译文</summary>

作者质疑的是调查覆盖的内容。*despite* 先承认样本很大，随后指出样本再大也补不上一个漏问的问题。

尽管这项调查的样本规模异常庞大，它却没能反映出，在末班车早早收班的日子里，居民有多常选择步行。

</details>

## 一期报告包含什么

| 环节 | 你可以核对的内容 |
| --- | --- |
| 选文 | 5–8 篇候选的原文链接、来源、题材和推荐理由。逐篇核对历史，按六项指标评分，总分至少 22/30，每项至少 3/5。 |
| 定篇 | 从文章深度、语言价值、思辨空间说明选择。列出原题、作者、日期、可核实范围，分清引文和改写。 |
| 精读 | 先画出论证结构，再做分段翻译和讲解。包括 10–12 张词卡、5–6 个表达、2–3 个长难句及文化背景。 |
| 练习 | 3–5 道理解或思辨题及参考答案、一道 IELTS Task 2 及写作提示、一个听写或复述任务及核对文本。 |
| 回看 | 会话内保留精读正文，另存可搜索目录、跳转、打印的 HTML。记录当期主文和难度反馈。 |

### 下期为什么会换一本刊物？

假设今天的主文来自 Aeon，接下来 **5 期**自动选文都会跳过它。第 6 期起，它可以重新参与筛选，但仍需通过作者、体裁、主线等检查。冷却按交付期数计算，一天读两期就前进两期。指定文章可以豁免冷却，仍会记入历史。

脚本只检查传入的字段。文章来源是否可信、两篇文章是否在讲同一件事、整组候选是否足够多样，由 Agent 根据[选文规范](skills/daily-english-reading-coach/references/output-spec.md)判断。网页访问受限时，应披露核实范围，必要时换文。

## 文件与隐私

默认报告写在当前工作目录。难度反馈和选文历史保存在 `~/.workbuddy/data/daily-english-reading-coach/`，包含阅读主题、作者和链接。跨设备不会自动同步。使用共享电脑或云端 Agent 前，请先看[数据位置、备份与故障排查](docs/guide.md)。

```text
skills/daily-english-reading-coach/    安装时只需这个目录
├── SKILL.md                           触发条件与精读流程
├── agents/openai.yaml                 界面名称和默认提示
├── references/                        选文规范、难度模板、HTML 交付规则
├── scripts/                           历史校验、档案初始化、报告命名
└── assets/                            带交互目录的 HTML 模板
docs/                                  使用指南和六张报告截图
tests/                                 隔离真实账本的离线测试
tools/                                 构建安装包
.github/                               自动检查、Issue 和 PR 模板
```

## 一起改进

下一步优先考虑让整组候选也能自动校验，再探索词卡导出和延迟复习。每项都有[验收标准](ROADMAP.md)。如果遇到连续选中同一媒体、例句出处不清或目录定位错误，欢迎带上脱敏后的复现步骤。[贡献指南](CONTRIBUTING.md) · [版本记录](CHANGELOG.md)

项目沿用原包的 [MIT 许可](LICENSE)。示例里引用的文章和第三方内容保留各自权利。项目独立开发，感谢 LearnAndRecord 带来的启发。
