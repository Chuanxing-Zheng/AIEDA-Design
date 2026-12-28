"""在新副本中读取图页、PCB 和指定电阻信息，供填写配置。"""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import time
from cli_result import decode_result, UncertainExecution

HERE = Path(__file__).resolve().parent
SPECS = ("Value", "Tolerance", "Power(Watts)", "Voltage-Supply(Max)", "Supplier Footprint")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("cli", "project", "ref", "out"):
        p.add_argument("--" + key, required=True)
    a = p.parse_args()
    src, out = Path(a.project).resolve(), Path(a.out).resolve()
    if not src.is_file() or src.suffix.lower() != ".eprj3" or out.exists() or out.is_relative_to(src.parent):
        p.error("需要完整 .eprj3 工程和源工程外的新输出目录")
    if not re.fullmatch(r"R[1-9][0-9]*", a.ref):
        p.error("位号须为单个电阻，例如 R3")
    if any(x.is_symlink() for x in src.parent.rglob("*")):
        p.error("源工程含符号链接，请先准备自包含副本")
    out.mkdir(parents=True)
    project = out / "project"
    shutil.copytree(src.parent, project)
    session = None
    uncertain = False

    def call(*args):
        nonlocal uncertain
        try:
            r = subprocess.run([a.cli, *map(str, args)], capture_output=True, encoding="utf8", errors="replace", timeout=240)
        except subprocess.TimeoutExpired:
            uncertain = True
            raise RuntimeError("CLI 超时，状态未知。保留副本并核实会话，勿自动重试")
        try:
            return decode_result(r.stdout, r.returncode, r.stderr, str(args[0]))
        except UncertainExecution:
            uncertain = True
            (out / "uncertain-response.txt").write_text(r.stdout + "\n" + r.stderr, encoding="utf8")
            raise

    def invoke(code):
        f = out / "inspect.js"
        f.write_text(code, encoding="utf8")
        return call("invoke", "--session", session, "--ext-uuid", "eda", "--code-file", f, "--timeout", "180000")

    try:
        doctor = call("doctor") or {}
        if not doctor.get("connected") or not doctor.get("versionMatch"):
            raise RuntimeError("EDA 桥接未连接或版本不匹配")
        opened = call("open", "--path", project / src.name, "--headless", "true")
        if Path(opened["path"]).resolve() != (project / src.name).resolve():
            raise RuntimeError("会话路径不匹配")
        session = opened["sessionId"]
        for _ in range(15):
            state = invoke((HERE / "ready.js").read_text(encoding="utf8")) or {}
            if state.get("schematics") and state.get("pcbs"):
                break
            time.sleep(2)
        else:
            raise RuntimeError("工程文档未就绪")
        results = []
        for schematic in state["schematics"]:
            for page in schematic["page"]:
                code = """const p=await eda.dmt_EditorControl.openDocument(PAGE);
await eda.dmt_EditorControl.waitForDocumentReady(p);
await eda.dmt_EditorControl.activateDocument(p);
return (await eda.sch_PrimitiveComponent.getAll()).filter(x=>x.getState_Designator()===REF)
.map(x=>({ref:x.getState_Designator(),part:x.getState_SupplierId(),footprint:x.getState_Footprint()?.name,props:x.getState_OtherProperty()}));"""
                code = code.replace("PAGE", json.dumps(page["uuid"])).replace("REF", json.dumps(a.ref))
                for component in invoke(code) or []:
                    props = component.pop("props") or {}
                    component["specs"] = {k: props.get(k) for k in SPECS}
                    results.append({"schematic_name": schematic["name"], "page_name": page["name"],
                                    "page_uuid": page["uuid"], "project_id": schematic["parentProjectUuid"], **component})
        report = {"components": results, "pcbs": [{"name": b["name"], "uuid": b["uuid"],
                   "project_id": b["parentProjectUuid"]} for b in state["pcbs"]]}
        (out / "inspection.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf8")
        print(out / "inspection.json")
    finally:
        if uncertain:
            (out / "session-uncertain.json").write_text(
                json.dumps({"sessionId": session, "action": "核查会话和工程，勿自动重试"}, ensure_ascii=False),
                encoding="utf8")
        if session and not uncertain:
            call("session", "close", "--session", session, "--destroy", "true")


if __name__ == "__main__":
    main()
