"""T3：缺陷注入审查回归（离线可复现）。

夹具源自 V2.0 真实审查发现：JP1 短路陷阱 / DC 座机械干涉 / 天线铺铜。
运行: python tests/t3_review_gate.py
预期: PASS — 三个缺陷夹具分别命中 R-JMP-01/R-MECH-01/R-ANT-01，干净板 0 违规。
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tideforge.review_gate import check  # noqa: E402

EXPECT = {
    "jp1_short": "R-JMP-01",
    "mech_interference": "R-MECH-01",
    "antenna_copper": "R-ANT-01",
    "clean_board": None,
}


def main():
    errs = []
    results = {}
    for name, want in EXPECT.items():
        board = json.loads((ROOT / f"fixtures/defects/{name}.json").read_text(encoding="utf-8"))
        v = check(board)
        rules = sorted({x["rule"] for x in v})
        results[name] = rules
        if want is None:
            if v:
                errs.append(f"{name}: 干净板误报 {rules}")
        else:
            if want not in rules:
                errs.append(f"{name}: 未命中 {want}（实际 {rules}）")
    (ROOT / "builds").mkdir(exist_ok=True)
    (ROOT / "builds/t3_report.json").write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    if errs:
        print("FAIL:"); [print(" -", e) for e in errs]; return 1
    print("PASS: JP1短路→R-JMP-01 / DC座干涉→R-MECH-01 / 天线铺铜→R-ANT-01 / 干净板0误报 → builds/t3_report.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())