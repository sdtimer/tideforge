"""T4：网表一致性回放（真实 V4.2 双侧网表，离线可复现）。

运行: python tests/t4_netlist_parity.py
预期: PASS — 46 网络 / 102 器件，原理图↔PCB 逐引脚 0 差异。
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def conn(obj):
    m = defaultdict(set)
    parts = set()
    for uid, c in obj["components"].items():
        ref = c["props"].get("Designator", "?")
        parts.add(ref)
        for num, pi in (c.get("pinInfoMap") or {}).items():
            n = pi.get("net")
            if n:
                m[n].add(f"{ref}.{num}")
    return m, parts


def main():
    d = json.loads((ROOT / "fixtures/netlist_parity_v42.json").read_text(encoding="utf-8"))
    S, sp = conn(d["s"])
    P, pp = conn(d["p"])
    errs = []
    if set(S) != set(P):
        errs.append(f"网络集合不一致: only_sch={sorted(set(S)-set(P))} only_pcb={sorted(set(P)-set(S))}")
    diffs = [n for n in set(S) & set(P) if S[n] != P[n]]
    if diffs:
        errs.append(f"引脚差异网络: {diffs}")
    if sp != pp:
        errs.append(f"器件集合不一致: {sorted(sp ^ pp)}")
    if len(S) != 46 or len(sp) != 102:
        errs.append(f"规模不符: nets={len(S)} parts={len(sp)}（预期 46/102）")
    if errs:
        print("FAIL:"); [print(" -", e) for e in errs]; return 1
    print(f"PASS: V4.2 回放 — {len(S)} 网络 / {len(sp)} 器件 / 逐引脚 0 差异")
    return 0


if __name__ == "__main__":
    sys.exit(main())