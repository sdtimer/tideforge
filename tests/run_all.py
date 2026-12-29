"""统一测试入口：python tests/run_all.py

依次运行 T1–T4（全部离线可复现，无需 EDA 客户端/API Key），汇总 PASS/FAIL。
在线段（真实 .eprj3 生成）另见: python -m tideforge build … --schematic
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TESTS = ["t1_schematic.py", "t2_revision.py", "t3_review_gate.py", "t4_netlist_parity.py"]


def main():
    fails = []
    for t in TESTS:
        r = subprocess.run([sys.executable, str(ROOT / "tests" / t)], cwd=ROOT)
        if r.returncode != 0:
            fails.append(t)
    print("=" * 50)
    if fails:
        print(f"SUMMARY: FAIL {fails}")
        return 1
    print(f"SUMMARY: ALL PASS ({len(TESTS)} tests)")
    return 0


if __name__ == "__main__":
    sys.exit(main())