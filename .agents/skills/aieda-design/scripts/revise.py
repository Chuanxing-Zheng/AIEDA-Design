"""在独立副本中执行单个电阻替换。"""
import argparse
import json
from pathlib import Path
from cli_result import decode_result, UncertainExecution
import re
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
REQUIRED_SPECS = ("Value", "Tolerance", "Power(Watts)", "Voltage-Supply(Max)", "Supplier Footprint")


def validate_config(cfg):
    if not isinstance(cfg, dict):
        raise ValueError("配置须为 JSON 对象")
    for key in ("schematic_name", "page_name", "page_uuid", "pcb_uuid", "ref", "old_part", "new_part"):
        if not isinstance(cfg.get(key), str) or not cfg[key].strip():
            raise ValueError("配置字段缺失或为空 " + key)
    if not re.fullmatch(r"R[1-9][0-9]*", cfg["ref"]):
        raise ValueError("仅支持单个电阻位号，例如 R3")
    if not all(re.fullmatch(r"C[0-9]+", cfg[k]) for k in ("old_part", "new_part")):
        raise ValueError("料号须为 C 后接数字")
    if cfg["old_part"] == cfg["new_part"]:
        raise ValueError("新旧料号必须不同")
    specs = cfg.get("approved")
    if not isinstance(specs, dict) or any(not isinstance(specs.get(k), str) or not specs[k].strip() for k in REQUIRED_SPECS):
        raise ValueError("须填写全部批准的电气参数和封装")
    if set(specs) != set(REQUIRED_SPECS):
        raise ValueError("approved 只能包含规定的五项参数")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cli", required=True, help="本机 lceda-pro.exe 完整路径")
    ap.add_argument("--project", required=True, help="原始完整工程的 .eprj3 文件")
    ap.add_argument("--config", required=True, help="已确认的换料配置 JSON")
    ap.add_argument("--out", required=True, help="尚不存在的运行目录")
    args = ap.parse_args()
    src = Path(args.project).resolve()
    out = Path(args.out).resolve()
    if src.suffix.lower() != ".eprj3" or not src.is_file():
        ap.error("需要完整目录工程的 .eprj3 文件")
    if out.exists() or out.is_relative_to(src.parent):
        ap.error("输出目录必须不存在且位于源工程外")
    cfg = json.loads(Path(args.config).read_text(encoding="utf-8-sig"))
    try:
        validate_config(cfg)
    except ValueError as exc:
        ap.error(str(exc))
    if any(p.is_symlink() for p in src.parent.rglob("*")):
        ap.error("源工程含符号链接，请先准备自包含副本")
    out.mkdir(parents=True)
    logs = out / "receipts"
    logs.mkdir()
    project = out / "project"
    shutil.copytree(src.parent, project)
    export = project / "manufacturing" / "aieda-revision"
    export.mkdir(parents=True, exist_ok=False)
    cfg["export_dir"] = export.as_posix()
    (logs / "config.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf8")
    session = None
    uncertain = False

    def call(name, *argv):
        nonlocal uncertain
        try:
            p = subprocess.run([args.cli, *map(str, argv)], capture_output=True,
                               timeout=240, encoding="utf-8", errors="replace")
        except subprocess.TimeoutExpired:
            uncertain = True
            raise RuntimeError("CLI 超时，执行状态未知。保留会话，核查后再处理")
        (logs / (name + ".stdout")).write_text(p.stdout, encoding="utf8")
        (logs / (name + ".stderr")).write_text(p.stderr, encoding="utf8")
        try:
            return decode_result(p.stdout, p.returncode, p.stderr, name)
        except UncertainExecution:
            uncertain = True
            raise

    def invoke(name, template):
        code = (HERE / template).read_text(encoding="utf8").replace(
            "const c=CONFIG;", "const c=" + json.dumps(cfg, ensure_ascii=True) + ";", 1)
        path = logs / (name + ".js")
        path.write_text(code, encoding="utf8")
        return call(name, "invoke", "--session", session, "--ext-uuid", "eda", "--code-file", path, "--timeout", "180000")

    def wait_ready(prefix):
        for i in range(15):
            state = invoke(f"{prefix}-ready-{i}", "ready.js") or {}
            if state.get("schematics") and state.get("pcbs"):
                return state
            time.sleep(2)
        raise RuntimeError("工程文档未就绪，停止写入")

    try:
        doctor = call("doctor", "doctor") or {}
        if not doctor.get("connected") or not doctor.get("versionMatch"):
            raise RuntimeError("EDA 桥接未连接或版本不匹配")
        opened = call("open", "open", "--path", project / src.name, "--headless", "true")
        if Path(opened["path"]).resolve() != (project / src.name).resolve():
            raise RuntimeError("会话路径不匹配")
        session = opened["sessionId"]
        state = wait_ready("open")
        sheets = [s for s in state["schematics"] if s["name"] == cfg["schematic_name"]
                  and any(p["uuid"] == cfg["page_uuid"] and p["name"] == cfg["page_name"]
                          for p in s["page"])]
        boards = [b for b in state["pcbs"] if b["uuid"] == cfg["pcb_uuid"]]
        if len(sheets) != 1 or len(boards) != 1 or sheets[0]["parentProjectUuid"] != boards[0]["parentProjectUuid"]:
            raise RuntimeError("副本图页与 PCB 归属不匹配")
        cfg["project_id"] = sheets[0]["parentProjectUuid"]
        (logs / "bound-config.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf8")
        invoke("revise", "revise.js")
        call("close", "session", "close", "--session", session, "--destroy", "true")
        session = None
        opened = call("reopen", "open", "--path", project / src.name, "--headless", "true")
        session = opened["sessionId"]
        state = wait_ready("reopen")
        if not any(s["parentProjectUuid"] == cfg["project_id"] for s in state["schematics"]):
            raise RuntimeError("重开工程身份变化")
        invoke("verify-export", "verify_export.js")
        result = subprocess.run([sys.executable, "-B", str(HERE / "check_bom.py"),
                                 "--bom", str(export / "revision-BOM.xlsx"),
                                 "--placement", str(export / "revision-PickPlace.xlsx"),
                                 "--ref", cfg["ref"], "--part", cfg["new_part"]],
                                capture_output=True, encoding="utf8", errors="replace")
        (logs / "bom-check.json").write_text(result.stdout, encoding="utf8")
        if result.returncode:
            raise RuntimeError("制造文件核对失败：" + result.stderr + result.stdout)
        print("工程及回执已保存", out)
    finally:
        if uncertain:
            (logs / "session-uncertain.json").write_text(
                json.dumps({"sessionId": session, "action": "核查会话和工程，勿自动重试"}, ensure_ascii=False),
                encoding="utf8")
        if session and not uncertain:
            call("close-final", "session", "close", "--session", session, "--destroy", "true")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
