# 参与改进

欢迎提交选文反例、句法纠错、可访问性建议和脚本修复。复现时可用虚构标题、机构和 `example.org` 链接代替真实阅读史。请勿在公开 Issue 提交登录信息、家庭目录、完整账本或受限文章。

## 在哪里修改

| 目标 | 入口 |
| --- | --- |
| 触发条件、指定文章、反馈处理 | [SKILL.md](skills/daily-english-reading-coach/SKILL.md) |
| 候选结构、评分、词卡字段 | [output-spec.md](skills/daily-english-reading-coach/references/output-spec.md) |
| 冷却与去重 | [diversity.py](skills/daily-english-reading-coach/scripts/diversity.py) |
| 难度档案 | [初始化脚本](skills/daily-english-reading-coach/scripts/calibration.py) 和 [空白模板](skills/daily-english-reading-coach/references/difficulty-calibration.md) |
| HTML 交互和文件名 | [HTML 模板](skills/daily-english-reading-coach/assets/reading-report-template.html)、[交付规范](skills/daily-english-reading-coach/references/html-delivery.md) 和 [路径脚本](skills/daily-english-reading-coach/scripts/resolve_output_path.py) |

## 本地验证

在仓库根目录使用 Python 3.9 或更新版本。测试使用临时目录，不会读写个人历史。

```bash
python3 -m unittest discover -s tests -v
python3 tools/package.py
```

修改窗口规则时，分别测试命中、刚过期和空历史。新增运行时文件时同步更新 `tools/package.py` 的文件清单。修改提示词或 HTML 后，还需要在独立的测试档案上人工检查以下场景。

| 输入 | 观察点 |
| --- | --- |
| 今日精读 | 自动选文有可访问的候选链接、自检表和选择理由，交付后只记录主文 |
| 指定最近用过的来源中的新文章 | 说明冷却例外，检查来源，交付后仍更新历史 |
| 昨天那篇太难了 | 更新反馈，不把反馈当作新一期记账 |
| 只翻译这句中文 | 不启动整期精读 |
| 打开报告，缩窄到手机宽度，搜索「练习」 | 目录可展开、筛选和跳转，表格可水平滚动，打印预览隐藏侧栏 |

## 提交和发布

每个 PR 尽量解决一个问题，说明可复现的变化。涉及数据结构时附旧档案迁移和回退方法。提交前检查 `git status --short`，保证生成的报告、个人数据和 `dist/` 不在提交中。

维护者发布时同步更新 `SKILL.md` 的 `metadata.version`、首页安装包名和 [CHANGELOG](CHANGELOG.md)。从同一个提交打标签并构建，将 `dist/` 里的技能 ZIP 和对应的 `.sha256` 作为 GitHub Release 附件。源码压缩包和技能安装包用途不同。
