import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

from tools.package import ROOT, SKILL, build


class DistributionTests(unittest.TestCase):
    def test_install_and_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            archive = build(work)
            with ZipFile(archive) as package:
                self.assertIsNone(package.testzip())
                sources = {p.relative_to(SKILL).as_posix() for p in SKILL.rglob("*")
                           if p.is_file() and "__pycache__" not in p.parts and not p.name.startswith(".")}
                self.assertEqual(set(package.namelist()),
                                 {f"{SKILL.name}/{name}" for name in sources | {"LICENSE"}})
                package.extractall(work)
            script = work / SKILL.name / "scripts" / "diversity.py"
            result = subprocess.run(
                [sys.executable, str(script), "constraints"], check=True, cwd=work,
                env={**os.environ, "DIVERSITY_LEDGER": str(work / "test.json")},
                capture_output=True, text=True, encoding="utf-8")
            self.assertIn("已记录 0 期", result.stdout)

    def test_document_links(self):
        for path in [*ROOT.glob("*.md"), *(ROOT / "docs").rglob("*.md")]:
            for target in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
                if target.startswith(("https://", "http://", "#")):
                    continue
                self.assertTrue((path.parent / target.split("#")[0]).exists(), f"{path}: {target}")
