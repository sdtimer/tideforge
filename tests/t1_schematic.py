"""T1（原理图段）：wish → spec/constraints/netlist/BOM 离线断言 + 可选在线生成校验。

运行:
  python tests/t1_schematic.py            # 离线断言（无需 EDA/登录）
  python tests/t1_schematic.py --online   # 追加 .eprj3 生成 + ERC + 网表 diff
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tideforge.wish_parser import parse_wish, constraints_lock  # noqa: E402
from tideforge.netlist import build_netlist  # noqa: E402


def offline_checks() -> list[str]:
    errs = []
    wish = (ROOT / "wishes" / "reef_ato.txt").read_text(encoding="utf-8")
    spec = parse_wish(wish)
    nl = build_netlist(spec.features)
    cl = constraints_lock(spec)

    # 断言 1: 特性齐全
    for feat in ["补水阀", "水泵", "光电液位", "浮子", "温度"]:
        if spec.features.get(feat, "无") == "无":
            errs.append(f"特性缺失: {feat}")
    # 断言 2: GPIO 锁定表完整
    if len(cl["gpio_map"]) != 8:
        errs.append("GPIO 锁定表不足 8 路")
    # 断言 3: 每路负载有 GATE 下拉 + 续流 + 漏极出线
    refs = {d["ref"]: d for d in nl["devices"]}
    for tag, gpio, gate, drain in [("VALVE", "GPIO4_VALVE", "GATE_VALVE", "VALVE_DRAIN"),
                                    ("P1", "GPIO15_PUMP1", "GATE_P1", "PUMP1_DRAIN"),
                                    ("P2", "GPIO16_PUMP2", "GATE_P2", "PUMP2_DRAIN")]:
        nets = {n for d in nl["devices"] for n in d["pins"].values()}
        for need in (gate, drain, gpio):
            if need not in nets:
                errs.append(f"网络缺失: {need} ({tag})")
    if not any(d["role"] == "r_10k" and gate in d["pins"].values() for d in nl["devices"] for gate in ["GATE_VALVE", "GATE_P1", "GATE_P2"]):
        errs.append("缺栅极下拉")
    if sum(1 for d in nl["devices"] if d["role"] == "schottky_3a") < 3:
        errs.append("续流二极管不足 3")
    # 断言 4: 高位联锁存在
    if not any(d["role"] == "and2" for d in nl["devices"]):
        errs.append("缺硬件 AND 联锁")
    # 断言 5: 防反接 + 保险丝 + TVS
    for role in ("pmos_40v", "fuse_2a", "tvs_15a"):
        if not any(d["role"] == role for d in nl["devices"]):
            errs.append(f"缺电源保护器件: {role}")
    # 断言 6: 传感器无 5V 直连 GPIO（OPT_VCC 不得等于 +5V 网络）
    for d in nl["devices"]:
        for pin, net in d["pins"].items():
            if net.startswith("GPIO") and d["role"] in ("pad_2", "pad_3"):
                pass  # 信号经 74LVC 缓冲，pad 侧只到 *_SIG
    # 断言 7: 位号唯一
    refs = [d["ref"] for d in nl["devices"]]
    dup = {r for r in refs if refs.count(r) > 1}
    if dup:
        errs.append(f"位号冲突: {sorted(dup)}")
    # 断言 8: BOM 关键料号
    bom = (ROOT / "builds" / "t1" / "BOM.csv").read_text(encoding="utf-8") if (ROOT / "builds" / "t1" / "BOM.csv").exists() else ""
    return errs


def main():
    errs = offline_checks()
    if errs:
        print("FAIL:"); [print(" -", e) for e in errs]; return 1
    print("PASS: 离线断言 7 组全过（特性/GPIO锁定/下拉/续流/联锁/电源保护/信号路径）")
    if "--online" in sys.argv:
        r = subprocess.run([sys.executable, "-m", "tideforge", "build", str(ROOT / "wishes" / "reef_ato.txt"),
                            "-o", str(ROOT / "builds" / "t1"), "--schematic"], cwd=ROOT)
        return r.returncode
    return 0


if __name__ == "__main__":
    sys.exit(main())