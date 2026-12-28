"""检查独立复制的 Skill 能否运行离线入口。"""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1] / ".agents/skills/aieda-design"


class SkillBundleTests(unittest.TestCase):
    def test_standalone_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / ".agents/skills/aieda-design"
            shutil.copytree(SKILL, copy, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            scripts = copy / "scripts"
            for entry in ("revise.py", "inspect_project.py", "check_bom.py",
                          "divider/design.py", "divider/check_layout_geometry.py"):
                with self.subTest(entry=entry):
                    result = subprocess.run([sys.executable, "-X", "utf8", "-B", str(scripts / entry), "--help"],
                                            cwd=tmp, capture_output=True, text=True, encoding="utf8")
                    self.assertEqual(result.returncode, 0, result.stderr)
            result = subprocess.run(
                [sys.executable, "-X", "utf8", "-B", str(scripts / "divider/plan.py"),
                 "--spec", str(copy / "references/divider-spec.example.json"),
                 "--catalog", str(copy / "references/divider-catalog.example.json")],
                cwd=tmp, capture_output=True, text=True, encoding="utf8")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIsInstance(json.loads(result.stdout), dict)


if __name__ == "__main__":
    unittest.main()
