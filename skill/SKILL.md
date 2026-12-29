---
name: tideforge
description: >-
  海缸控制器"许愿式"AI 硬件开发工作流。从一句产品构想生成规格书/约束锁/网表/BOM，
  经嘉立创 EDA CLI 生成可编辑 .eprj3，执行审查门禁（跳线短路/机械干涉/天线净空/
  失效安全/网表一致性），增量改版保留锁定约束。触发词：TideForge、许愿造板、
  海缸控制板、ATO 硬件生成、审查门禁、增量改版。
---

# TideForge 潮汐工坊

## 何时使用

用户给出一句硬件产品构想（尤其是水族/海缸补水换水控制器），要求端到端生成
可编辑嘉立创 EDA 工程并闭环验证时。

## 工作流

```
1. python -m tideforge build <wish.txt> -o builds/<name>
   → spec.md / constraints.lock.json / netlist.json / BOM.csv（离线，无需 EDA）
2. python tests/run_all.py
   → T1 规格断言 / T2 改版约束锁定 / T3 缺陷门禁回归 / T4 网表一致性回放
3. （需嘉立创 EDA 桌面端 ≥4.1.118 + 登录）
   python -m tideforge build <wish.txt> -o builds/<name> --schematic
   → 真实 .eprj3 原理图 + ERC 报告
4. 增量改版: tideforge.revision.apply(netlist, constraints, change)
   → 最小 diff + 锁定断言 + revision_report
5. 审查: tideforge.review_gate.check(board)
   → R-JMP-01 / R-MECH-01 / R-ANT-01 / R-FAILSAFE-01
```

## 嘉立创 EDA CLI 硬约束（实测沉淀，违反即失败）

1. 命令一律运行时 `--help` / `doc api --search→--class-name→--method-name` 发现，禁止凭记忆。
2. 单文件 `.epro2/.eprj2` 不能 `open` 成当前工程；用
   `sys_FileManager.importProjectByProjectFile(file,'JLCEDA Pro',…,{operation:'Offline Client Local Path',folderPath:…,fileFormat:'eprj3'})`。
3. 板框唯一可靠路径：`pcb_PrimitivePolyline.create('', 11, closedPolygon, w, lock)`；
   `pcb_PrimitiveLine.create` 仅铜层；手写 `.epcb2` 记录行尾必须 `|` 否则被静默跳过。
4. 自动布线用**标准引擎**（板框就位后）；极速引擎 ULTRA_FAST 对普通板产出 pairs 0。
5. DRC 报 Netlist Error 但网表一致时，先 `importChanges(schUuid,true)` 刷新缓存再复测。
6. Source 写后等屏障：`waitForPersistReady`（落盘）/`waitForAllDocsConsistent`（网表/DRC 读）。
7. 器件放置用 `lib_Device.get(uuid)` 的 name/libraryUuid/subPartName；放置后
   `sch_SourcePin.getGeometry` 验证引脚名再布线。
8. 导出逐文件调用（合并 invoke 会超时）；File 用 `arrayBuffer()+btoa` 回传。
9. 扩展内 `fetch` 被禁；读本地文件用 `sys_FileSystem.readFileFromFileSystem`。
10. 会话用完 `session close --destroy`；`origin:user` 的窗口绝不关。
11. 离线模式可绕登录建工程，但云库搜索仍需登录；桥接被并行会话占用时用
    `TIDEFORGE_SESSION` 环境变量复用已存会话。
12. 复核报告措辞：位号在网表"查无"≠"存在但未连"——先确认位号集合再下结论
    （V4.2 误报 R28/R29 教训：该位号属旧版，本版电阻只编到 R27）。

## 领域默认值

见 `tideforge/domain/reef_ato.md`（GPIO 锁定表、失效安全规则、器件经验）。
变更任何锁定约束必须显式更新 constraints.lock.json 并重跑 T2。

## 验收

`python tests/run_all.py` 全 PASS 为最低门槛；在线段另需 ERC 0 error。