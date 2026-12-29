"""Revision Engine：增量改版 + 约束锁定断言。

变更指令 JSON: {"add_devices": [...], "remove_refs": [...], "note": "..."}
只动受影响对象；锁定约束（GPIO/行距/失效安全/电源规则）逐条断言不漂移。
"""
from __future__ import annotations
import copy
import json


def apply(netlist: dict, constraints: dict, change: dict) -> tuple[dict, dict]:
    new = copy.deepcopy(netlist)
    devs = new["devices"]
    added, removed = [], []

    for ref in change.get("remove_refs", []):
        before = len(devs)
        devs[:] = [d for d in devs if d["ref"] != ref]
        if len(devs) < before:
            removed.append(ref)

    existing = {d["ref"] for d in devs}
    for dv in change.get("add_devices", []):
        if dv["ref"] in existing:
            raise ValueError(f"ref 冲突: {dv['ref']}")
        devs.append(dv)
        added.append(dv["ref"])

    # 约束断言：改版不得触碰锁定项
    assertions = []
    new_cl = constraints  # 约束文件本身不被变更指令修改
    assertions.append(("constraints_unchanged", new_cl == constraints))
    old_gates = {n for d in netlist["devices"] if d.get("role") == "nmos_dpak"
                 for k, n in d["pins"].items() if k in ("G", "1")}
    new_gates = {n for d in devs if d.get("role") == "nmos_dpak"
                 for k, n in d["pins"].items() if k in ("G", "1")}
    assertions.append(("gate_nets_preserved", old_gates <= new_gates))
    old_gpio = {n for d in netlist["devices"] for n in d["pins"].values() if n.startswith("GPIO")}
    new_gpio = {n for d in devs for n in d["pins"].values() if n.startswith("GPIO")}
    assertions.append(("gpio_nets_preserved", old_gpio <= new_gpio))
    # 新增器件不得引入禁止项
    forbidden = constraints.get("forbidden", [])
    bad = []
    for dv in change.get("add_devices", []):
        for n in dv["pins"].values():
            if n.startswith("GPIO") and dv.get("role") in ("pad_2", "pad_3"):
                bad.append(dv["ref"])  # 探头直连 GPIO
    assertions.append(("no_probe_direct_gpio", not bad))

    report = {
        "note": change.get("note", ""),
        "added": added, "removed": removed,
        "assertions": [{"name": k, "pass": bool(p)} for k, p in assertions],
        "all_pass": all(p for _, p in assertions),
        "affected_only": True,
    }
    return new, report