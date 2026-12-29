"""Review Gate：审查门禁规则库（源自 V2.0 真实缺陷 + V4 复核经验）。

规则:
- R-JMP-01   跳线公共端不得与电源轨直连（V2.0 JP1 短路陷阱）
- R-MECH-01  模块投影区内接插件本体/插头空间干涉（V2.0 DC 座事故）
- R-ANT-01   天线净空区不得有铜（V2.0 整面铺铜问题）
- R-FAILSAFE-01 每路功率栅极必须有下拉到 GND（失效安全）
- R-NET-PARITY  原理图↔PCB 网表逐引脚一致（见 tests/t4）

输入 board.json 结构见 fixtures/defects/。
"""
from __future__ import annotations

RAILS = {"+3V3", "+5V", "+12V", "BUCK_5V", "VIN_RAW", "VIN_SW", "VIN_FUSED"}


def _intersect(a, b) -> bool:
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])


def check(board: dict) -> list[dict]:
    v = []
    b = board.get("board", {})
    proj = b.get("module_projection")
    keep = b.get("antenna_keepout")

    # R-JMP-01
    for j in board.get("jumpers", []):
        pads = j.get("pads", {})
        common = pads.get(str(j.get("common", "2")), "")
        others = {n for k, n in pads.items() if k != str(j.get("common", "2"))}
        if common in RAILS and any(o in RAILS and o != common for o in others):
            v.append({"rule": "R-JMP-01", "ref": j.get("ref"),
                      "msg": f"跳线公共端={common} 与其他电源档 {sorted(others & RAILS)} 切换即短路"})

    # R-MECH-01
    if proj:
        for c in board.get("components", []):
            bb = c.get("bbox_mm")
            if not bb:
                continue
            if _intersect(bb, proj["bbox"]):
                h = c.get("height_mm", 0)
                if c.get("role") == "dc_jack" or h > proj.get("standoff_mm", 8.5):
                    v.append({"rule": "R-MECH-01", "ref": c.get("ref"),
                              "msg": f"本体高 {h}mm / 插头空间 与模块投影干涉（净高 {proj.get('standoff_mm')}mm）"})

    # R-ANT-01
    if keep:
        for cu in board.get("copper", []):
            if _intersect(cu["bbox_mm"], keep["bbox"]):
                v.append({"rule": "R-ANT-01", "ref": cu.get("net"),
                          "msg": f"{cu.get('layer')} 层铜箔侵入天线净空区"})

    # R-FAILSAFE-01
    nl = board.get("netlist")
    if nl:
        devs = nl.get("devices", [])
        gates = {n for d in devs if d.get("role") == "nmos_dpak"
                 for k, n in d["pins"].items() if k in ("G", "1")}
        for g in gates:
            ok = any(d.get("role") in ("r_10k",) and g in d["pins"].values()
                     and "GND" in d["pins"].values() for d in devs)
            if not ok:
                v.append({"rule": "R-FAILSAFE-01", "ref": g, "msg": "栅极网络缺下拉到 GND"})
    return v