#!/usr/bin/env python3
"""Locate, initialize and migrate the single difficulty-calibration file.

The skill keeps exactly ONE source of truth for its calibration log:
  - default: ~/.workbuddy/data/daily-english-reading-coach/difficulty-calibration.md
  - override: environment variable CALIBRATION_FILE

Users never maintain two copies. On first run this script:
  1. creates the target directory if needed;
  2. if the target is missing/blank, looks for an older copy with real history
     (legacy cwd copy, CALIBRATION_LEGACY_FILE, or the skill's seed template)
     and migrates it;
  3. otherwise seeds a blank template.

Subcommands:
  path    print the absolute path to the calibration file (ensure it exists)
  read    print the file contents (ensure it exists)
  init    create/migrate only, print a short status line
  status  print target path, source used and whether it has history

Safety: an existing log with real history is NEVER overwritten. The --blank
flag only affects a first-time empty install (useful for testing a brand-new
package); it is ignored if the target already holds history.

Usage:
  python calibration.py path
  python calibration.py read
  python calibration.py init [--blank]
  python calibration.py status
"""

import argparse
import os
import re
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
SEED_FILE = SKILL_DIR / "references" / "difficulty-calibration.md"
DEFAULT_TARGET = (
    Path.home() / ".workbuddy" / "data" / "daily-english-reading-coach" / "difficulty-calibration.md"
)
DATE_ROW = re.compile(r"^\|\s*\d{4}-\d{2}-\d{2}\s*\|", re.MULTILINE)

BUILTIN_BLANK = """# 难度校准档案 / Difficulty Calibration Log

本文件记录每期精读的选文难度自评与使用者反馈，用于让选文难度逐期递进、持续校准。首次使用时历期记录为空，随每次交付逐行追加。

**使用规则**：
- Step 1 选材前必读：查看上期难度与反馈，默认持平或略升，有明确反馈时按反馈校准。
- Step 6 交付后必更新：追加本期一行，有反馈就如实记，无反馈标「待反馈」。
- 难度基准：选文原始难度必须**高于雅思 7.5**，面向 8–9 进阶读者；精讲把理解拉到 8–9。
- 判定门槛（命中 ≥3 条才算合格）：①长难句密集 ②抽象论证/思辨强 ③词汇学术/专业/低频 ④修辞与逻辑结构可解析 ⑤需背景知识。
- 排除项：大众健康/生活指南、how-to 清单体、短讯快报、普通读者说明文（难度约 6–7，不合格）。
- Step 0 选材前还须运行 `python scripts/diversity.py constraints` 取本期多样性硬约束。

**与多样性账本的分工（v1.2.0）**：本档案只管「难度自评 + 具体主线避让」。来源机构、学科大类、思想流派、体裁、地域/立场视角、作者、URL 的冷却与去重，全部由 `scripts/diversity.py` 维护的独立账本自动计算，请勿在本档案中重复维护，也不要手工编辑账本 JSON。

---

## 历期记录

| 日期 | 主线 | 选定文章 | 难度自评（命中项） | 使用者反馈 |
|---|---|---|---|---|
| （示例，可删） | 主题词 | 文章标题（来源） | 合格：文体，命中①②③④⑤ | 待反馈 |

> 追加行数无上限。难度自评对照上方 5 条门槛写命中编号，并用一句话说明文体与难点。

---

## 校准结论与行动项

（记录重大校准决定，无则留空。）

---

## 下一期预设（每次运行前必读）

### 主题避让清单（已用主线，禁止重复）

| 主线 | 期次 | 选定文章 |
|---|---|---|
| （示例，可删） | YYYY-MM-DD | 文章标题 |

**下一期须选全新主线**。建议从未用领域取材：语言哲学 / 时间记忆 / 法律政治哲学 / 艺术美学 / 教育 / 城市建筑 / 战争和平 / 数学本质 / 音乐社会学等；仍须满足难度门槛。

### 难度目标

- 基线：维持 **7.5–8** 区间的深度评论/学术随笔，向 **8–8.5** 缓慢推进；不得回落到大众科普或指南体。
- 命中门槛：5 项须满足 **≥3 条**；词卡须覆盖学术/低频义项。
- 校准：交付后按使用者反馈更新本档案；使用者说「太简单」则上调，说「太难」则微降但不得低于 7.5。

### 档案存放（单一真相源，自动管理）

- 唯一档案：`~/.workbuddy/data/daily-english-reading-coach/difficulty-calibration.md`（或 `CALIBRATION_FILE` 指定位置）
- 由 `python scripts/calibration.py path` 定位；脚本负责创建、迁移与定位，用户与定时任务都不需要手工同步。
- 多样性账本：`~/.workbuddy/data/daily-english-reading-coach/selection-ledger.json`（或 `DIVERSITY_LEDGER` 指定位置），由 `python scripts/diversity.py path|constraints|check|record` 管理，与难度档案相互独立。
"""


def has_history(path: Path) -> bool:
    try:
        return bool(DATE_ROW.search(path.read_text(encoding="utf-8")))
    except (OSError, UnicodeDecodeError):
        return False


def resolve_target() -> Path:
    override = os.environ.get("CALIBRATION_FILE", "").strip()
    if override:
        return Path(override).expanduser().resolve()
    return DEFAULT_TARGET


def legacy_candidates() -> list[Path]:
    """Places an older version of the skill may have written its log to."""
    out = []
    env_legacy = os.environ.get("CALIBRATION_LEGACY_FILE", "").strip()
    if env_legacy:
        out.append(Path(env_legacy).expanduser())
    out.append(Path.cwd() / "difficulty-calibration.md")
    out.append(SEED_FILE)
    seen = set()
    unique = []
    for p in out:
        key = str(p.resolve()) if p.exists() else str(p)
        if key not in seen:
            seen.add(key)
            unique.append(p)
    return unique


def ensure(force_blank: bool = False) -> tuple[Path, str]:
    target = resolve_target()
    # Safety first: never overwrite a non-empty log, including initial preferences,
    # regardless of flags. This protects the user's accumulated calibration data.
    if target.exists() and target.read_text(encoding="utf-8").strip():
        return target, "existing"

    target.parent.mkdir(parents=True, exist_ok=True)
    source = None
    if not force_blank:
        for candidate in legacy_candidates():
            if candidate.exists() and has_history(candidate) and candidate.resolve() != target:
                source = candidate
                break

    if source is not None:
        content = source.read_text(encoding="utf-8")
        note = f"migrated from {source}"
    elif SEED_FILE.exists() and not force_blank:
        content = SEED_FILE.read_text(encoding="utf-8")
        note = "created from skill template"
    else:
        content = BUILTIN_BLANK
        note = "created from built-in blank template"

    target.write_text(content, encoding="utf-8")
    return target, note


def main() -> int:
    parser = argparse.ArgumentParser(description="Manage the single calibration source of truth.")
    parser.add_argument("command", choices=["path", "read", "init", "status"])
    parser.add_argument("--blank", action="store_true", help="force a blank log, ignore legacy history")
    args = parser.parse_args()

    if args.command == "init":
        target, note = ensure(force_blank=args.blank)
        print(f"Calibration file ready: {target} ({note})")
        return 0

    target, note = ensure(force_blank=args.blank)
    if args.command == "path":
        print(target)
    elif args.command == "read":
        sys.stdout.write(target.read_text(encoding="utf-8"))
    elif args.command == "status":
        print(f"target: {target}")
        print(f"source: {note}")
        print(f"history: {'yes' if has_history(target) else 'no'}")
        print(f"override: {os.environ.get('CALIBRATION_FILE', '(unset)')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
