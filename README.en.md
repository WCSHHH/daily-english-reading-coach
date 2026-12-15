# Daily English Reading Coach

[简体中文](README.md) · [Report screenshots](docs/gallery.md) · [Roadmap](ROADMAP.md) · [MIT](LICENSE)

A Chinese-language Agent Skill for advanced readers of English. Ask for **今日精读** (“today’s close reading”) or bring an article of your own. The agent explains the argument, dissects difficult sentences, and turns the reading into practice. You get the lesson in chat and a printable HTML copy with a searchable table of contents.

Inspired by LearnAndRecord, the author runs the skill as a recurring WorkBuddy task. Scheduling and notifications belong to the host. [Original post](https://xhslink.com/o/ATPT4PqZ6bB)

![Sample reading report showing the article shortlist and navigation](docs/images/01.png)

## Install

Use an agent with web search, local file access, and Python 3.9 or newer. The helper scripts use only the standard library. The host model writes the lesson.

- **WorkBuddy** — Upload the versioned skill ZIP under Skills → Add Skill → Upload Skill. To build it from source, run `python3 tools/package.py` from the repository root and use the ZIP in `dist/`. [WorkBuddy documentation](https://www.codebuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/Skills-Market)
- **Codex** — Copy the entire [skill folder](skills/daily-english-reading-coach) into `~/.agents/skills/` or the project’s `.agents/skills/`. [Local skill discovery](https://learn.chatgpt.com/docs/build-skills)

Try this in Codex CLI.

```text
$daily-english-reading-coach Pick an essay outside my recent reading topics.
Explain where the writer anticipates an objection. Save the HTML in reports/.
```

## What changes from one issue to the next?

The agent checks 5–8 candidates against a local reading history. Once a publication is selected, it sits out the next five issues. The script also checks author, genre, subject and viewpoint constraints. The agent evaluates source quality and difficulty, checks the shortlist as a whole, and distinguishes quotations from paraphrases. An article you specify can bypass cooldowns and still counts towards future selections.

A lesson includes 10–12 vocabulary cards, 2–3 complex sentences, comprehension questions, an IELTS Task 2 prompt and a dictation or retelling exercise. The IELTS 7.5–9 range describes the intended audience only.

## Data and development

The report goes to your working directory. Preferences and article metadata, including URLs, are stored under `~/.workbuddy/data/daily-english-reading-coach/`. Set `CALIBRATION_FILE` and `DIVERSITY_LEDGER` to override the individual files. The host may send context to its model provider. Keep private reading logs out of issues and commits.

Run `python3 -m unittest discover -s tests -v` to check the scripts offline. The [usage guide](docs/guide.md), [contribution guide](CONTRIBUTING.md) and [changelog](CHANGELOG.md) are in Chinese. Third-party excerpts remain subject to their own terms.
