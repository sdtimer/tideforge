"""T2：增量改版 + 约束锁定断言（离线可复现）。

运行: python tests/t2_revision.py
预期: PASS — 变更只新增 C18/C19，锁定约束/GPIO/栅极网络零漂移，断言全过。
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tideforge.revision import apply  # noqa: E402


def main():
    nl = json.loads((ROOT / "builds/t1/netlist.json").read_text(encoding="utf-8"))
    cl = json.loads((ROOT / "builds/t1/constraints.lock.json").read_text(encoding="utf-8"))
    ch = json.loads((ROOT / "changes/add_decoupling.json").read_text(encoding="utf-8"))
    new, rep = apply(nl, cl, ch)
    errs = []
    if not rep["all_pass"]:
        errs.append("约束断言未全过: " + json.dumps(rep["assertions"], ensure_ascii=False))
    if rep["added"] != ["C18", "C19"]:
        errs.append(f"新增对象不符: {rep['added']}")
    if len(new["devices"]) != len(nl["devices"]) + 2:
        errs.append("器件数变化不符（应仅 +2）")
    # 原有器件逐一不变
    old = {d["ref"]: d for d in nl["devices"]}
    for d in new["devices"]:
        if d["ref"] in old and d != old[d["ref"]]:
            errs.append(f"原有器件被改动: {d['ref']}")
    out = ROOT / "builds/t2"
    out.mkdir(parents=True, exist_ok=True)
    (out / "netlist_revised.json").write_text(json.dumps(new, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "revision_report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    if errs:
        print("FAIL:"); [print(" -", e) for e in errs]; return 1
    print("PASS: 增量改版仅 +C18/C19；约束/GPIO/栅极网络零漂移；原器件逐一不变 → builds/t2/")
    return 0


if __name__ == "__main__":
    sys.exit(main())