#!/usr/bin/env python3
"""Zero-maintenance diversity ledger for the daily English intensive-reading skill.

The ledger is the single source of truth for WHAT HAS ALREADY BEEN READ.
It records one entry per delivered issue: source, discipline, school of thought,
genre, region, stance, author, topic and URL. All cooldowns / caps / dedup
checks are computed from the tail of this log, so they roll forward by themselves
as new issues are recorded. Users never edit this file by hand.

Storage:
  default: ~/.workbuddy/data/daily-english-reading-coach/selection-ledger.json
  override: environment variable DIVERSITY_LEDGER

Subcommands:
  path        print the ledger path (create an empty ledger if missing)
  constraints print this issue's hard constraints + priority suggestions
  check       validate ONE candidate against all diversity rules (exit 1 on violation)
  record      append the delivered issue to the ledger
  migrate     import history from the calibration log (one-off, skips duplicates)
  status      print path, entry count and the last few entries

Examples:
  python diversity.py constraints
  python diversity.py check --source "The Atlantic" --discipline "科技与AI" \
      --genre "深度评论" --school "技术悲观" --region "美国" --author "X" \
      --title "Article title" --url "https://..."
  python diversity.py record --date YYYY-MM-DD --source "The Atlantic" \
      --discipline "科技与AI" --genre "深度评论" --region "美国" --topic "AI 与劳动" \
      --title "Article title" --url "https://..."
  python diversity.py migrate

Rule constants (in issues, not days):
  SOURCE_COOLDOWN = 5      same publication cannot be the main text within 5 issues
  SOURCE_WINDOW = 10 / CAP = 3   same publication at most 3 times in 10 issues
  SCHOOL_COOLDOWN = 4      same intellectual tradition cannot repeat within 4 issues
  GENRE_COOLDOWN = 3       same article type cannot repeat within 3 issues
  AUTHOR_COOLDOWN = 6      same author cannot repeat within 6 issues
  DISCIPLINE_WINDOW = 4 / CAP = 2   same broad subject at most twice in 4 issues
  REGION_WINDOW = 5 / MIN_KINDS = 2  at least 2 regional viewpoints in any 5 issues
  topic / title / URL are deduplicated against the entire history
"""

import argparse
import hashlib
import tempfile
import json
import os
import re
import sys
from pathlib import Path

DEFAULT_LEDGER = (
    Path.home() / ".workbuddy" / "data" / "daily-english-reading-coach" / "selection-ledger.json"
)

SOURCE_COOLDOWN = 5
SOURCE_WINDOW = 10
SOURCE_WINDOW_CAP = 3
SCHOOL_COOLDOWN = 4
GENRE_COOLDOWN = 3
AUTHOR_COOLDOWN = 6
DISCIPLINE_WINDOW = 4
DISCIPLINE_WINDOW_CAP = 2
REGION_WINDOW = 5
REGION_MIN_KINDS = 2

DISCIPLINES = [
    "哲学思想", "心理与认知", "经济金融", "科技与AI", "时事政治", "法律",
    "历史", "社会学", "语言与文学", "艺术美学", "教育", "环境与气候",
    "健康医学", "数学与自然科学", "商业", "文化研究", "其他",
]
SCHOOLS = [
    "分析哲学", "大陆哲学", "认知科学", "自由主义", "保守主义", "进步主义",
    "马克思主义", "女性主义", "技术乐观", "技术悲观", "后现代主义",
    "实证主义", "人文主义", "无明确流派", "其他",
]
GENRES = [
    "深度评论", "学术随笔", "论文/综述解读", "深度报道/特稿", "书评",
    "访谈实录", "演讲实录", "数据报告解读", "文化批评", "历史叙事",
    "播客逐字稿", "其他",
]
REGIONS = ["美国", "英国", "欧洲大陆", "东亚", "全球南方", "中东", "拉美", "跨国/全球", "其他"]
STANCES = ["自由派", "保守派", "中间/多元", "激进批判", "技术乐观", "技术悲观", "无明确立场", "其他"]
TIERS = ["知名外刊/深度报纸", "权威杂志/思想平台", "学术期刊/论文", "科研机构/智库", "官方演讲/实录"]


def empty_ledger() -> dict:
    return {"schema": 1, "entries": []}


# ---------- I/O ----------

def ledger_path() -> Path:
    override = os.environ.get("DIVERSITY_LEDGER", "").strip()
    if override:
        return Path(override).expanduser().resolve()
    return DEFAULT_LEDGER


def load(path: Path) -> dict:
    if not path.exists():
        return empty_ledger()
    data = json.loads(path.read_text(encoding="utf-8"))
    if (not isinstance(data, dict) or data.get("schema", 1) != 1
            or not isinstance(data.get("entries"), list)
            or not all(isinstance(row, dict) for row in data["entries"])):
        raise ValueError("无法识别账本结构或版本")
    return data


def save(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        staged = Path(tmp.name)
    try:
        staged.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        staged.replace(path)
    finally:
        staged.unlink(missing_ok=True)


# ---------- normalization ----------

def norm_source(value: str) -> str:
    s = (value or "").strip().lower()
    s = re.sub(r"^https?://(www\.)?", "", s)
    s = re.sub(r"^www\.", "", s)
    s = s.split("/")[0]
    s = re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "", s)
    return s


def norm_text(value: str) -> str:
    return re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "", (value or "").strip().lower())


def url_hash(url: str) -> str:
    return hashlib.sha1(norm_text(url).encode("utf-8")).hexdigest()[:12] if url else ""


def tail(entries: list, n: int) -> list:
    return entries[-n:] if n > 0 else entries


def counter(entries: list, key: str) -> dict:
    out = {}
    for e in entries:
        v = (e.get(key) or "").strip()
        if v:
            out[v] = out.get(v, 0) + 1
    return out


def describe(entries: list, key: str, limit: int = 0) -> str:
    """'Aeon×3(1,2,5期前)' style summary; index 0 = last issue."""
    seen = {}
    for i, e in enumerate(reversed(entries)):
        if limit and i >= limit:
            break
        v = (e.get(key) or "").strip()
        if v and v not in seen:
            seen[v] = [i + 1]
        elif v:
            seen[v].append(i + 1)
    return "、".join(f"{k}×{len(v)}（{','.join(str(x) for x in v)}期前）" for k, v in seen.items()) or "无"


# ---------- constraints ----------

def build_constraints(entries: list) -> dict:
    last_source = tail(entries, SOURCE_COOLDOWN)
    source_cooled = {norm_source(e.get("source", "")) for e in last_source if e.get("source")}

    # Quotas include the proposal. Cooldowns count only prior issues.
    prior = tail(entries, SOURCE_WINDOW - 1)
    names = {norm_source(e["source"]): e["source"] for e in prior if e.get("source")}
    counts = counter([{"key": norm_source(e.get("source"))} for e in prior], "key")
    source_capped = {names[k] for k, v in counts.items() if v >= SOURCE_WINDOW_CAP}

    schools = {(e.get("school") or "").strip() for e in tail(entries, SCHOOL_COOLDOWN)}
    genres = {(e.get("genre") or "").strip() for e in tail(entries, GENRE_COOLDOWN)}
    authors = {norm_text(e.get("author", "")) for e in tail(entries, AUTHOR_COOLDOWN) if e.get("author")}

    subjects = counter(tail(entries, DISCIPLINE_WINDOW - 1), "discipline")
    disciplines_capped = {k for k, v in subjects.items() if v >= DISCIPLINE_WINDOW_CAP}

    prior_regions = tail(entries, REGION_WINDOW - 1)
    prior_region_names = {e["region"].strip() for e in prior_regions if e.get("region")}
    need_region = len(prior_regions) == REGION_WINDOW - 1 and len(prior_region_names) < REGION_MIN_KINDS

    recent_stance = [(e.get("stance") or "").strip() for e in tail(entries, 2)]
    stance_consecutive = (
        [recent_stance[0]] if len(recent_stance) == 2
        and recent_stance[0] == recent_stance[1]
        and recent_stance[0] not in ("", "无明确立场", "中间/多元", "其他")
        else []
    )

    topics = {norm_text(e.get("topic", "")) for e in entries if e.get("topic")}
    titles = {norm_text(e.get("title", "")) for e in entries if e.get("title")}
    hashes = {e.get("url_hash") or url_hash(e.get("url")) for e in entries if e.get("url_hash") or e.get("url")}

    # priority suggestions: least recently used among known values
    def lru(key: str, pool: list) -> list:
        used_at = {}
        for i, e in enumerate(reversed(entries)):
            v = (e.get(key) or "").strip()
            if v and v not in used_at:
                used_at[v] = i + 1
        return [v for v in sorted(pool, key=lambda x: -used_at.get(x, 999))][:4]

    return {
        "issued": len(entries),
        "source_cooled_names": [e.get("source", "") for e in last_source if e.get("source")],
        "source_cooled_keys": source_cooled,
        "source_capped": source_capped,
        "schools": schools,
        "genres": genres,
        "authors": authors,
        "disciplines_capped": disciplines_capped,
        "region_used": prior_region_names,
        "need_region": need_region,
        "stance_consecutive": stance_consecutive,
        "topics": topics,
        "titles": titles,
        "hashes": hashes,
        "prefer_disciplines": lru("discipline", DISCIPLINES),
        "prefer_genres": lru("genre", GENRES),
        "prefer_regions": lru("region", REGIONS),
    }


def print_constraints(entries: list) -> None:
    c = build_constraints(entries)
    print(f"=== 本期多样性硬约束（已记录 {c['issued']} 期）===")
    print("\n[1] 来源冷却 · 以下来源最近 %d 期内已用，禁止作为主文来源：" % SOURCE_COOLDOWN)
    print("    " + (describe(tail(entries, SOURCE_COOLDOWN), "source") if entries else "无（首批，任意合规来源）"))
    print("[2] 来源窗口上限 · %d 期内同一来源最多 %d 期，以下来源已触顶，本期禁用：" % (SOURCE_WINDOW, SOURCE_WINDOW_CAP))
    print("    " + ("、".join(sorted(c["source_capped"])) or "无"))
    print("[3] 思想流派冷却 · 最近 %d 期不得重复：" % SCHOOL_COOLDOWN)
    print("    " + ("、".join(sorted(x for x in c["schools"] if x)) or "无"))
    print("[4] 体裁冷却 · 最近 %d 期不得重复：" % GENRE_COOLDOWN)
    print("    " + ("、".join(sorted(x for x in c["genres"] if x)) or "无"))
    print("[5] 作者去重 · 最近 %d 期不得重复：" % AUTHOR_COOLDOWN)
    print("    " + (describe(tail(entries, AUTHOR_COOLDOWN), "author") if entries else "无"))
    print("[6] 学科配额 · 最近 %d 期同一学科大类最多 %d 次，以下已触顶禁止：" % (DISCIPLINE_WINDOW, DISCIPLINE_WINDOW_CAP))
    print("    " + ("、".join(sorted(c["disciplines_capped"])) or "无"))
    print("[7] 地域视角 · 含本期 %d 期须覆盖 ≥%d 种，此前窗口内有 %d 种 (%s)%s" % (
        REGION_WINDOW, REGION_MIN_KINDS, len(c["region_used"]),
        "、".join(sorted(x for x in c["region_used"] if x)) or "无",
        " → 本期必须引入新地域视角" if c["need_region"] else ""))
    if c["stance_consecutive"]:
        print("    ！连续 2 期同一立场，本期须换视角：" + "、".join(c["stance_consecutive"]))
    print("[8] 永久去重 · 已用主线 %d 条、标题 %d 条、URL %d 条（本期逐条比对，禁止重复）" % (
        len(c["topics"]), len(c["titles"]), len(c["hashes"])))
    print("\n=== 优先建议（最久未用优先，非强制）===")
    print("学科大类：" + "、".join(c["prefer_disciplines"]) or "无")
    print("体裁：" + "、".join(c["prefer_genres"]) or "无")
    print("地域视角：" + "、".join(c["prefer_regions"]) or "无")
    print("\n=== 候选池结构硬要求 ===")
    print("5–8 篇候选中：不同来源机构 ≥ ceil(篇数/2)、来源门类 ≥3、体裁 ≥3、学科大类 ≥3、地域视角 ≥2；单一来源最多 2 篇。")
    print("抓取便利性（某站能否直取全文）不得作为选源理由；受限来源按硬规则 11 交叉核实。")


# ---------- check ----------

def check_one(entries: list, cand: dict) -> list:
    c = build_constraints(entries)
    problems = []
    src = cand.get("source", "").strip()
    if src:
        key = norm_source(src)
        if key in c["source_cooled_keys"]:
            problems.append(f"来源冷却：{src} 在最近 {SOURCE_COOLDOWN} 期内已用")
        if key in {norm_source(name) for name in c["source_capped"]}:
            problems.append(f"来源触顶：{src} 在前 {SOURCE_WINDOW - 1} 期已用 ≥{SOURCE_WINDOW_CAP} 次")
    for field, bad, label in (
        ("school", c["schools"], "思想流派冷却"),
        ("genre", c["genres"], "体裁冷却"),
    ):
        v = (cand.get(field) or "").strip()
        if v and v in bad:
            problems.append(f"{label}：{v} 在最近 {SCHOOL_COOLDOWN if field == 'school' else GENRE_COOLDOWN} 期内已用")
    v = (cand.get("discipline") or "").strip()
    if v in c["disciplines_capped"]:
        problems.append(f"学科配额：{v} 前 {DISCIPLINE_WINDOW - 1} 期已用 ≥{DISCIPLINE_WINDOW_CAP} 次")
    region = (cand.get("region") or "").strip()
    if c["need_region"] and (not region or region in c["region_used"]):
        problems.append(f"地域视角：含本期的 {REGION_WINDOW} 期内须覆盖至少 {REGION_MIN_KINDS} 种地域")
    st = (cand.get("stance") or "").strip()
    if st and st in c["stance_consecutive"]:
        problems.append(f"立场连续：已连续 2 期 {st}，本期须换视角")
    a = norm_text(cand.get("author", ""))
    if a and a in c["authors"]:
        problems.append(f"作者去重：{cand.get('author')} 在最近 {AUTHOR_COOLDOWN} 期内已用")
    t = norm_text(cand.get("topic", ""))
    if t and t in c["topics"]:
        problems.append(f"主线重复：{cand.get('topic')} 已用过")
    ti = norm_text(cand.get("title", ""))
    if ti and ti in c["titles"]:
        problems.append(f"标题重复：{cand.get('title')} 已用过")
    h = url_hash(cand.get("url", ""))
    if h and h in c["hashes"]:
        problems.append("URL 重复：该链接已用过")
    return problems


# ---------- record ----------

def make_entry(args) -> dict:
    return {
        "date": args.date or "",
        "topic": args.topic or "",
        "title": args.title or "",
        "source": args.source or "",
        "source_tier": args.tier or "",
        "discipline": args.discipline or "",
        "school": args.school or "无明确流派",
        "genre": args.genre or "",
        "region": args.region or "跨国/全球",
        "stance": args.stance or "无明确立场",
        "author": args.author or "",
        "url": args.url or "",
        "url_hash": url_hash(args.url or ""),
    }


# ---------- migrate ----------

DISCIPLINE_RULES = [
    (r"AI|人工智能|编程|算法|科技|游戏|机器人", "科技与AI"),
    (r"经济|资本主义|金融|就业|贸易|劳动力", "经济金融"),
    (r"哲学|意识|心智|意志|形而上学|理性|认识论|知识本质", "哲学思想"),
    (r"心理|认知|精神病|睡眠|健康", "心理与认知"),
    (r"气象|气候|极端天气|环境|生态", "环境与气候"),
    (r"性别|领导|演化|人类学|社会", "社会学"),
    (r"文学|奇幻|魔法|语言", "语言与文学"),
    (r"法律|政治|宗教", "法律"),
    (r"艺术|美学|音乐", "艺术美学"),
    (r"历史|战争|和平", "历史"),
]
GENRE_RULES = [
    (r"播客", "播客逐字稿"),
    (r"学术随笔", "学术随笔"),
    (r"深度评论", "深度评论"),
    (r"论文|综述", "论文/综述解读"),
    (r"演讲", "演讲实录"),
    (r"报道|新闻|指南", "深度报道/特稿"),
    (r"文学批评|书评", "书评"),
]
REGION_RULES = [
    (r"aeon|spectator|economist|guardian|financial times|new statesman", "英国"),
    (r"atlantic|new york|bloomberg|washington post|plain english|harper|foreign affairs|foreign policy", "美国"),
]


def guess(patterns: list, text: str, default: str) -> str:
    for pattern, value in patterns:
        if re.search(pattern, text, re.IGNORECASE):
            return value
    return default


def migrate_from_log(log_path: Path) -> list:
    text = log_path.read_text(encoding="utf-8") if log_path.exists() else ""
    rows = re.findall(r"^\|\s*(\d{4}-\d{2}-\d{2})\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|", text, re.M)
    entries = []
    for d, topic, article, note in rows:
        if "示例" in d or "可删" in d:
            continue
        topic = re.sub(r"（.*?）|\(.*?\)", "", topic).strip()
        article = article.strip()
        inner = ""
        m = re.search(r"[（(]([^）)]*)[）)]", article)
        if m:
            inner = m.group(1)
        src_parts = [p.strip() for p in re.split(r"[,，]", inner)] if inner else []
        source = src_parts[0] if src_parts else ""
        source = re.sub(r"(播客逐字稿|官网|原站|深度评论|学术随笔|指南).*$", "", source).strip()
        author = src_parts[1] if len(src_parts) > 1 else ""
        title = re.sub(r"[（(].*?[）)]", "", article).strip()
        blob = topic + " " + article + " " + note
        discipline = guess(DISCIPLINE_RULES, blob, "其他")
        genre = guess(GENRE_RULES, blob, "学术随笔")
        school = "分析哲学" if discipline in ("哲学思想", "心理与认知") else "无明确流派"
        region = guess(REGION_RULES, source, "跨国/全球")
        tier = "权威杂志/思想平台" if norm_source(source) == "aeon" else (
            "知名外刊/深度报纸" if region in ("美国", "英国") and source else "")
        entries.append({
            "date": d, "topic": topic, "title": title, "source": source,
            "source_tier": tier, "discipline": discipline, "school": school,
            "genre": genre, "region": region, "stance": "无明确立场",
            "author": author, "url": "", "url_hash": url_hash(title),
            "_migrated": True,
        })
    return entries


# ---------- CLI ----------

def main() -> int:
    p = argparse.ArgumentParser(description="Diversity ledger: cooldowns, caps, dedup, record.")
    sub = p.add_subparsers(dest="command", required=True)

    sub.add_parser("path")
    sub.add_parser("status")
    sub.add_parser("constraints")
    sub.add_parser("migrate")

    c = sub.add_parser("check")
    for f in ("source", "tier", "discipline", "school", "genre", "region", "stance", "author", "topic", "title", "url"):
        c.add_argument("--" + f, default="")

    r = sub.add_parser("record")
    for f in ("date", "source", "tier", "discipline", "school", "genre", "region", "stance", "author", "topic", "title", "url"):
        r.add_argument("--" + f, default="")

    args = p.parse_args()
    path = ledger_path()

    if args.command == "path":
        if not path.exists():
            save(path, empty_ledger())
        print(path)
        return 0

    try:
        data = load(path)
    except (ValueError, OSError) as exc:
        p.error(f"无法读取账本 {path}，已停止操作，请检查或恢复备份。{exc}")
    entries = data["entries"]

    if args.command == "status":
        print(f"ledger: {path}")
        print(f"entries: {len(entries)}")
        for e in tail(entries, 5):
            print("  " + " | ".join(str(e.get(k, "")) for k in ("date", "topic", "source", "genre", "discipline")))
        return 0

    if args.command == "constraints":
        print_constraints(entries)
        return 0

    if args.command == "check":
        cand = {k: getattr(args, k) for k in ("source", "tier", "discipline", "school", "genre", "region", "stance", "author", "topic", "title", "url")}
        problems = check_one(entries, cand)
        if problems:
            print("FAIL — 该候选违反以下规则：")
            for x in problems:
                print("  - " + x)
            return 1
        print("PASS — 该候选未触发冷却、配额或去重规则（仍须过来源白名单与难度门槛）")
        return 0

    if args.command == "record":
        missing = [k for k in ("source", "discipline", "genre", "region") if not getattr(args, k).strip()]
        if missing:
            p.error("缺少必填字段 " + ", ".join(missing))
        entry = make_entry(args)
        entries.append(entry)
        data["entries"] = entries
        save(path, data)
        print(f"Recorded issue #{len(entries)}: {entry['date']} | {entry['topic']} | {entry['source']} | {entry['genre']}")
        return 0

    if args.command == "migrate":
        override = os.environ.get("CALIBRATION_FILE", "").strip()
        log = Path(override).expanduser() if override else (
            Path.home() / ".workbuddy" / "data" / "daily-english-reading-coach" / "difficulty-calibration.md"
        )
        incoming = migrate_from_log(log)
        def dedup_key(entry: dict) -> str:
            return (entry.get("url_hash") or norm_text(entry.get("title", ""))
                    or norm_text(entry.get("topic", "")) or "")
        existing = {dedup_key(e) for e in entries}
        titles = {norm_text(e.get("title")) for e in entries if e.get("title")}
        added = 0
        for e in incoming:
            key = dedup_key(e)
            title = norm_text(e.get("title"))
            if key and key not in existing and title not in titles:
                if title:
                    titles.add(title)
                e.pop("_migrated", None)
                entries.append(e)
                existing.add(key)
                added += 1
        data["entries"] = entries
        save(path, data)
        print(f"Migration from {log}: {len(incoming)} rows found, {added} added, total {len(entries)} entries.")
        for e in tail(entries, 5):
            print("  " + " | ".join(str(e.get(k, "")) for k in ("date", "topic", "source", "genre", "discipline")))
        return 0

    return 0


if __name__ == "__main__":
    sys.exit(main())
