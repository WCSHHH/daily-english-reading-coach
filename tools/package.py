"""Build the installable skill ZIP from an explicit list of public files."""

from hashlib import sha256
from pathlib import Path
import re
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "daily-english-reading-coach"
FILES = (
    "SKILL.md",
    "agents/openai.yaml",
    "assets/reading-report-template.html",
    "references/difficulty-calibration.md",
    "references/html-delivery.md",
    "references/output-spec.md",
    "scripts/calibration.py",
    "scripts/diversity.py",
    "scripts/resolve_output_path.py",
)


def build(output: Path) -> Path:
    header = (SKILL / "SKILL.md").read_text(encoding="utf-8").split("---", 2)[1]
    match = re.search(r'^  version: "(\d+\.\d+\.\d+)"$', header, re.M)
    if not match or f"name: {SKILL.name}\n" not in header:
        raise ValueError("Check skill name and metadata.version")
    seed = (SKILL / "references/difficulty-calibration.md").read_text(encoding="utf-8")
    if re.search(r"^\|\s*\d{4}-\d{2}-\d{2}\s*\|", seed, re.M):
        raise ValueError("Remove reading history from the seed before packaging")
    output.mkdir(parents=True, exist_ok=True)
    archive = output / f"{SKILL.name}-{match[1]}.zip"
    with ZipFile(archive, "w") as package:
        for name in (*FILES, "LICENSE"):
            source = ROOT / name if name == "LICENSE" else SKILL / name
            info = ZipInfo(f"{SKILL.name}/{name}")
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            package.writestr(info, source.read_bytes(), compress_type=ZIP_DEFLATED)
    checksum = sha256(archive.read_bytes()).hexdigest()
    archive.with_suffix(".zip.sha256").write_text(f"{checksum}  {archive.name}\n", encoding="ascii")
    return archive


if __name__ == "__main__":
    print(build(ROOT / "dist"))
