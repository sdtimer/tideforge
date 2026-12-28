"""Schematic Gen：netlist.json → 可编辑 .eprj3 原理图（经嘉立创 EDA CLI Source API）。

流程（555 练习实测路径）：
1. createProject（落 projects 根目录）→ 默认 Schematic1/P1
2. 逐器件：LCSC 料号/搜索词 → lib_Device.get → sch_SourcePrimitiveComponent.add
3. 逐引脚：getGeometry → stub 导线 + 网络标签（同网名即连通）
4. 电源符号 addNetFlag；屏障等待；sch_Drc.check 出 ERC 报告
"""
from __future__ import annotations
import json
import time
from pathlib import Path

DIRS = {"left": (-20, 0, 180), "right": (20, 0, 0), "top": (0, 20, 90), "bottom": (0, -20, 270)}


def _resolve_devices(eda, devices: list[dict], cache: dict) -> dict:
    """role/料号 → 系统库 {libraryUuid, name, subPartName}。cache 命中优先。"""
    resolved = {}
    todo_lcsc = []
    for dv in devices:
        key = dv["role"]
        if key in cache:
            resolved[dv["ref"]] = cache[key]
        elif dv.get("lcsc"):
            todo_lcsc.append((key, dv["lcsc"]))
    if todo_lcsc:
        pairs = json.dumps(todo_lcsc)
        js = eda.invoke(
            "const pairs=%s;const out={};"
            "for(const [key,id] of pairs){"
            "  try{const g=await eda.lib_Device.getByLcscIds(id,undefined,true);"
            "    const arr=Array.isArray(g)?g:(g&&g.devices)||[];"
            "    const hit=arr[0]||g;"
            "    const d=hit&&hit.uuid?await eda.lib_Device.get(hit.uuid):null;"
            "    if(d)out[key]={libraryUuid:d.libraryUuid,name:d.name,subPartName:(d.subPartNames&&d.subPartNames[0])||null};"
            "  }catch(e){out[key]={error:String(e.message||e).slice(0,60)};}"
            "}return out;" % pairs)
        for k, v in (js or {}).items():
            if v and not v.get("error"):
                cache[k] = v
                resolved.setdefault(next(d["ref"] for d in devices if d["role"] == k), v)
    # 剩余无料号角色：按搜索词
    todo_terms = {}
    for dv in devices:
        if dv["ref"] not in resolved or resolved.get(dv["ref"]) is None:
            if dv["role"] not in todo_terms:
                from .netlist import CATALOG
                term = CATALOG.get(dv["role"], {}).get("search")
                if term:
                    todo_terms[dv["role"]] = term
    if todo_terms:
        js = eda.invoke(
            "const terms=%s;const out={};"
            "for(const [role,wd] of Object.entries(terms)){"
            "  const g=await eda.lib_Device.batchSearchDevices({queries:[{wd,limit:1}]});"
            "  const d=g&&g[0]&&g[0].devices&&g[0].devices[0];"
            "  if(d){const full=await eda.lib_Device.get(d.uuid);"
            "    if(full)out[role]={libraryUuid:full.libraryUuid,name:full.name,subPartName:(full.subPartNames&&full.subPartNames[0])||null};}"
            "}return out;" % json.dumps(todo_terms))
        for k, v in (js or {}).items():
            cache[k] = v
        for dv in devices:
            if dv["role"] in (js or {}):
                resolved[dv["ref"]] = js[dv["role"]]
    return resolved


def generate(eda, project_name: str, netlist: dict, lib_cache_path: Path | None = None) -> dict:
    devices = netlist["devices"]
    cache = json.loads(lib_cache_path.read_text()) if lib_cache_path and lib_cache_path.exists() else {}
    resolved = _resolve_devices(eda, devices, cache)
    if lib_cache_path:
        lib_cache_path.write_text(json.dumps(cache, ensure_ascii=False, indent=1))

    # 新工程
    js = eda.invoke(
        "const tag='tf_'+Date.now()+'_r'+Math.random().toString(36).slice(2,6);"
        "const u=await eda.dmt_Project.createProject(%r+' '+tag,tag,undefined,undefined,'TideForge 自动生成');"
        "if(!u)throw new Error('createProject failed');"
        "await eda.dmt_Project.openProject(u);"
        "await eda.dmt_Project.waitForReady(u,30000);return u;" % project_name)
    pid = js
    time.sleep(1)
    schs = eda.invoke("return (await eda.dmt_Schematic.getAllSchematicsInfo()).map(s=>({n:s.name,p:s.page[0].name}));")
    ID = json.dumps({"projectId": pid, "schematicName": schs[0]["n"], "pageName": schs[0]["p"]})

    placed, skipped = {}, []
    for dv in devices:
        r = resolved.get(dv["ref"])
        if not r or r.get("error"):
            skipped.append({"ref": dv["ref"], "role": dv["role"], "why": (r or {}).get("error", "unresolved")})
            continue
        try:
            js = eda.invoke(
                "const res=await eda.sch_SourcePrimitiveComponent.add({...%s,libraryUuid:%r,name:%r,subPartName:%r,x:%d,y:%d,designator:%r});"
                "if(!res.ok)throw new Error(res.error.code+':'+String(res.error.message||'').slice(0,60));return res.value;" % (
                    ID, r["libraryUuid"], r["name"], r.get("subPartName"),
                    int(dv["place"][0]), int(dv["place"][1]), dv["ref"]))
            placed[dv["ref"]] = js["primitiveId"]
        except RuntimeError as e:
            skipped.append({"ref": dv["ref"], "role": dv["role"], "why": str(e)[:100]})
            continue

    # 引脚几何 + stub + 标签
    wire_log = []
    for dv in devices:
        pidm = placed.get(dv["ref"])
        if not pidm:
            continue
        pins = eda.invoke("const r=await eda.sch_SourcePin.getGeometry({...%s,primitiveId:%r});if(!r.ok)throw new Error(r.error.code);return r.value;" % (ID, pidm))
        byname = {}
        for p in pins:
            byname[str(p["pinNumber"])] = p
            if p.get("pinName"):
                byname[str(p["pinName"])] = p
        for key, net in dv["pins"].items():
            if not net:
                continue
            p = byname.get(str(key)) or byname.get({"G": "1", "D": "2", "S": "3"}.get(str(key), str(key)))
            if p is None:
                wire_log.append({"ref": dv["ref"], "pin": key, "err": "no-geom"})
                continue
            dx, dy, rot = DIRS.get(p.get("side", "right"), DIRS["right"])
            ex, ey = p["x"] + dx, p["y"] + dy
            net_clean = net.replace("'", "")
            js = eda.invoke(
                "const w=await eda.sch_SourcePrimitiveWire.add({...%s,line:[[%d,%d],[%d,%d]],net:%r});"
                "if(!w.ok)throw new Error('wire:'+w.error.code);"
                "const l=await eda.sch_SourcePrimitiveAttribute.addNetLabel({...%s,net:%r,x:%d,y:%d,rotation:%d});"
                "if(!l.ok)throw new Error('label:'+l.error.code);return 1;" % (ID, p["x"], p["y"], ex, ey, net_clean, ID, net_clean, ex, ey, rot))
            if js != 1:
                wire_log.append({"ref": dv["ref"], "pin": key, "err": "fail"})

    # 电源符号
    eda.invoke("const ns=[['GND','Ground',200,900],['+3V3','Power',700,900],['+5V','Power',850,900],['+12V','Power',1000,900],['BUCK_5V','Power',1150,900]];"
               "const o=[];for(const [n,t,x,y] of ns){const r=await eda.sch_SourcePrimitiveComponent.addNetFlag({...%s,type:t,net:n,x,y});o.push(r.ok);}"
               "const p=await eda.sch_SourceDocument.waitForPersistReady({projectId:%r});"
               "return {flags:o,persist:p.ok};" % (ID, pid))

    # ERC
    tab = eda.invoke("const s=(await eda.dmt_Schematic.getAllSchematicsInfo())[0];const t=await eda.dmt_EditorControl.openDocument(s.page[0].uuid);await eda.dmt_EditorControl.waitForDocumentReady(t,30000);await eda.sch_Document.waitForAllDocsConsistent({timeoutMs:60000});return t;")
    erc = eda.invoke("const r=await eda.sch_Drc.check(true,false,true);return Array.isArray(r)?{n:r.length,errors:r.filter(x=>x.type==='error').length,rules:[...new Set(r.map(x=>x.rule))]}:r;")
    return {"projectId": pid, "placed": len(placed), "skipped": skipped, "wire_log": wire_log[:20], "erc": erc}