import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1] / "skills" / "daily-english-reading-coach"
sys.path.insert(0, str(SKILL / "scripts"))
import diversity


class RotationTests(unittest.TestCase):
    def test_cooldowns_expire_at_distinct_boundaries(self):
        for key, value, length in [
            ("source", "Aeon", 5), ("genre", "书评", 3),
            ("school", "实证主义", 4), ("author", "Ann Yu", 6),
        ]:
            with self.subTest(key=key):
                article = {key: value}
                history = [article] + [{"region": "美国"}, {"region": "东亚"}] * 3
                history = history[:length]
                self.assertTrue(diversity.check_one(history, article))
                self.assertFalse(diversity.check_one(history + [{}], article))

    def test_region_requires_change_on_fifth_issue(self):
        a, b = {"region": "东亚"}, {"region": "英国"}
        self.assertFalse(diversity.check_one([a] * 3, a))
        self.assertTrue(diversity.check_one([b] + [a] * 4, a))
        self.assertFalse(diversity.check_one([a] * 4, b))

    def test_stance_is_blocked_only_for_third_repeat(self):
        a, b = {"stance": "技术乐观"}, {"stance": "技术悲观"}
        self.assertFalse(diversity.check_one([a], a))
        self.assertTrue(diversity.check_one([b, a, a], a))
        self.assertFalse(diversity.check_one([a, a], b))

    def test_subject_limit_includes_candidate(self):
        a, b = {"discipline": "历史", "region": "美国"}, {"discipline": "法律", "region": "东亚"}
        self.assertFalse(diversity.check_one([a], a))
        self.assertTrue(diversity.check_one([a, b, a], a))
        self.assertFalse(diversity.check_one([a, a, b, b], a))

    def test_publication_quota_includes_candidate_and_normalizes_names(self):
        history = [{"source": x} for x in ["Aeon", "AEON", "aeon"]] + [{"region": "美国"}, {"region": "东亚"}] * 3
        self.assertTrue(diversity.check_one(history, {"source": "Aeon"}))
        self.assertFalse(diversity.check_one(history + [{}], {"source": "Aeon"}))

    def test_permanent_duplicates(self):
        for key, value in [("url", "https://example.org/a"), ("topic", "城市记忆"),
                           ("title", "The Quiet City")]:
            item = {key: value}
            self.assertTrue(diversity.check_one([item] + [{"region": "美国"}, {"region": "东亚"}] * 10, item))


class CommandTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.log = self.root / "history.md"
        self.ledger = self.root / "history.json"
        self.env = dict(os.environ, CALIBRATION_FILE=str(self.log),
                        CALIBRATION_LEGACY_FILE="", DIVERSITY_LEDGER=str(self.ledger))

    def cli(self, script, *args, code=0):
        result = subprocess.run(
            [sys.executable, str(SKILL / "scripts" / (script + ".py")), *args],
            cwd=self.root, env=self.env, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, code, result.stderr or result.stdout)
        return result.stdout.strip()

    def test_record_and_check(self):
        args = ["--source", "Aeon", "--discipline", "历史", "--genre", "书评",
                "--region", "英国", "--title", "The Quiet City",
                "--url", "https://example.org/a"]
        self.cli("diversity", "check", *args)
        self.cli("diversity", "record", *args)
        self.cli("diversity", "check", *args, code=1)
        self.assertEqual(len(json.loads(self.ledger.read_text())["entries"]), 1)

    def test_invalid_history_is_not_overwritten(self):
        for broken in ["{", '{"entries":[null]}', '{"entries":"bad"}']:
            self.ledger.write_text(broken)
            self.cli("diversity", "record", "--source", "Aeon", "--genre", "书评",
                     "--discipline", "历史", "--region", "英国", code=2)
            self.assertEqual(self.ledger.read_text(), broken)

    def test_calibration_migrates_once(self):
        row = "| 2026-01-01 | 城市记忆 | The Quiet City（Aeon） | 合格 | 待反馈 |\n"
        (self.root / "difficulty-calibration.md").write_text(row)
        self.assertEqual(self.cli("calibration", "path"), str(self.log))
        self.cli("calibration", "init", "--blank")
        self.assertEqual(self.log.read_text(), row)
        for _ in range(2):
            self.cli("diversity", "migrate")
        self.assertEqual(len(json.loads(self.ledger.read_text())["entries"]), 1)

    def test_feedback_before_first_issue_survives(self):
        self.cli("calibration", "init")
        self.log.write_text("偏好文学评论")
        self.cli("calibration", "path")
        self.assertEqual(self.log.read_text(), "偏好文学评论")

    def test_report_path_plan(self):
        def plan(*args):
            return Path(self.cli("resolve_output_path", str(self.root), *args))
        first = plan()
        self.assertFalse(first.exists())
        first.touch()
        second = plan("--topic", "城市 / 记忆")
        self.assertEqual(second, first.with_name(first.stem + "-城市记忆.html"))
        second.touch()
        self.assertEqual(plan("--topic", "城市记忆"), second.with_name(second.stem + "-2.html"))

    def test_topic_is_only_used_on_collision(self):
        first = self.cli("resolve_output_path", str(self.root), "--topic", "文学")
        self.assertEqual(first, self.cli("resolve_output_path", str(self.root)))

    def test_missing_record_fields_do_not_create_history(self):
        self.cli("diversity", "record", "--source", "Aeon", code=2)
        self.assertFalse(self.ledger.exists())
