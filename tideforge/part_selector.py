"""Part Selector：netlist → BOM.csv。

模式:
- catalog（默认）: 用领域目录 LCSC 料号，离线可复现（replay）
- live: 经 CLI batchSearchDevices 实搜系统库，取首个候选并回写
"""
from __future__ import annotations
import csv
import io
from .netlist import CATALOG


def build_bom(devices: list[dict], mode: str = "catalog", eda=None) -> str:
    rows = []
    by_role: dict[str, list] = {}
    for dv in devices:
        by_role.setdefault(dv["role"], []).append(dv)
    for role, ds in by_role.items():
        cat = CATALOG.get(role, {})
        lcsc = cat.get("lcsc")
        if mode == "live" and eda and cat.get("search"):
            js = eda.invoke(
                "const g=await eda.lib_Device.batchSearchDevices({queries:[{wd:%r,limit:1}]});"
                "const d=g&&g[0]&&g[0].devices&&g[0].devices[0];"
                "return d?{uuid:d.uuid,title:d.displayTitle}:null;" % cat["search"])
            if js:
                ds[0]["lib_device"] = js
        for dv in ds:
            rows.append({
                "Designator": dv["ref"], "Role": role, "Value": dv["value"],
                "LCSC": lcsc or "", "Footprint": dv["footprint"],
                "Qty": "", "Notes": "catalog" if lcsc else "TBD-需人工核验",
            })
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=["Designator", "Role", "Value", "LCSC", "Footprint", "Qty", "Notes"])
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue()