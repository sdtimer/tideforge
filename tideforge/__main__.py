"""TideForge 流水线入口。

用法:
  python -m tideforge build <wish.txt> -o builds/t1 [--schematic] [--live-parts]
"""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path

from .wish_parser import parse_wish, constraints_lock
from .netlist import build_netlist
from .part_selector import build_bom


def main(argv=None):
    ap = argparse.ArgumentParser(prog="tideforge")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("wish", type=Path)
    b.add_argument("-o", "--out", type=Path, required=True)
    b.add_argument("--schematic", action="store_true", help="经嘉立创 EDA CLI 生成 .eprj3")
    b.add_argument("--live-parts", action="store_true", help="实搜系统库（默认用离线目录）")
    a = ap.parse_args(argv)

    wish_text = a.wish.read_text(encoding="utf-8")
    spec = parse_wish(wish_text)
    nl = build_netlist(spec.features)
    bom = build_bom(nl["devices"], mode="live" if a.live_parts else "catalog")

    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "spec.md").write_text(spec.to_markdown(), encoding="utf-8")
    (a.out / "constraints.lock.json").write_text(json.dumps(constraints_lock(spec), ensure_ascii=False, indent=1), encoding="utf-8")
    (a.out / "netlist.json").write_text(json.dumps(nl, ensure_ascii=False, indent=1), encoding="utf-8")
    (a.out / "BOM.csv").write_text(bom, encoding="utf-8")
    print(f"[ok] spec.md / constraints.lock.json / netlist.json / BOM.csv → {a.out}")
    print(f"     器件 {len(nl['devices'])} 个，网络 {len({n for d in nl['devices'] for n in d['pins'].values() if n})} 条")

    if a.schematic:
        from .eda_cli import EdaCli
        from .schematic_gen import generate
        import os
        eda = EdaCli()
        cache = Path(__file__).parent / "domain" / "lib_cache.json"
        reuse = os.environ.get("TIDEFORGE_SESSION")
        if reuse:
            eda.session = reuse  # 复用已存在的 CLI 会话（桥接被并行任务占用时）
        else:
            eda.open_bare()
        try:
            rep = generate(eda, "TideForge ATO", nl, cache)
            (a.out / "schematic_report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"[ok] 原理图生成: 放置 {rep['placed']}，跳过 {len(rep['skipped'])}，ERC {rep['erc']}")
        finally:
            eda.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())