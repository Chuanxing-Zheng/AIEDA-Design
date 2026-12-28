"""对自备工程运行成功、拒写和旧 BOM 三类 EDA 集成测试。"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("cli", "project", "config", "reject-config", "old-bom", "out"):
        p.add_argument("--" + key, required=True)
    a = p.parse_args()
    out, src = Path(a.out).resolve(), Path(a.project).resolve()
    if out.exists() or out.is_relative_to(src.parent):
        p.error("输出须为源工程外的新目录")
    config = json.loads(Path(a.config).read_text(encoding="utf-8-sig"))
    out.mkdir(parents=True)
    skill = Path(__file__).resolve().parents[1] / ".agents/skills/aieda-design/scripts"

    def run(name, args):
        r = subprocess.run([sys.executable, "-B", *map(str, args)], capture_output=True,
                           encoding="utf8", errors="replace", timeout=900)
        (out / (name + ".stdout")).write_text(r.stdout, encoding="utf8")
        (out / (name + ".stderr")).write_text(r.stderr, encoding="utf8")
        return r

    def revise(name, cfg):
        return run(name, [skill / "revise.py", "--cli", a.cli, "--project", src,
                          "--config", cfg, "--out", out / name])

    def digest(path):
        return hashlib.sha256(path.read_bytes()).digest()

    results = {}
    r = revise("A", a.config)
    results["A"] = {"exit": r.returncode, "pass": r.returncode == 0}
    if r.returncode:
        raise RuntimeError("A 未通过，请检查回执")
    r = revise("B", a.reject_config)
    differences = []
    for f in src.parent.rglob("*"):
        if f.is_file():
            g = out / "B/project" / f.relative_to(src.parent)
            if not g.is_file() or digest(f) != digest(g):
                differences.append(str(f.relative_to(src.parent)))
    results["B"] = {"exit": r.returncode, "changed_source_files": differences,
                    "pass": r.returncode == 1 and "footprint mismatch" in r.stderr and not differences}
    export = out / "A/project/manufacturing/aieda-revision"
    for label, bom, expected in (("C-stale", a.old_bom, 1), ("C-fresh", export / "revision-BOM.xlsx", 0)):
        r = run(label, [skill / "check_bom.py", "--bom", bom, "--placement", export / "revision-PickPlace.xlsx",
                        "--ref", config["ref"], "--part", config["new_part"]])
        results[label] = {"exit": r.returncode, "pass": r.returncode == expected and
                          (expected == 0 or config["ref"] in r.stdout)}
    (out / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf8")
    print(json.dumps(results, ensure_ascii=False))
    return 0 if all(v["pass"] for v in results.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
