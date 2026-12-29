# TideForge 潮汐工坊

> 海缸控制器"许愿式"AI 硬件开发工作流 —— 从一句产品构想到可编辑的嘉立创 EDA 工程、闭环审查、增量改版与固件。

#嘉立创EDA AI生态热身赛

## 这是什么

面向水族（海缸）自动补水/换水控制器的 AI 硬件开发工作流（**AI Agent 赛道 · Agent Skill + Workflow**），基于嘉立创 EDA 专业版桌面端 CLI 与 `.eprj3` 工程格式：

```
一句许愿 → 规格书/选型/约束锁 → .eprj3 原理图 → PCB → 审查门禁 → 增量改版 → 固件 → 制造文件
```

- **目标用户**：想 DIY 可靠水族控制器的鱼友；想把硬件开发交给 AI 工作流的开发者
- **解决的问题**：海缸补水换水 DIY 门槛高（画板、安全设计、固件），已有方案缺失效安全与闭环验证；AI 生成硬件多为"一次性出图"，缺审查门禁与约束保留
- **验收载体**：ESP32-S3 海缸 ATO/换水控制底板（真实项目驱动，已迭代至 V4.2 并通过原生复核）
- **差异点**：把"生成"升级为"生成→审查→修复→改版"闭环；审查规则来自真实项目缺陷库（V2.0 的 JP1 短路/DC 座干涉/天线铺铜 → V4.2 全部消除）

## 安装

```bash
git clone https://github.com/sdtimer/tideforge.git && cd tideforge
# 离线测试仅需 Python ≥3.9，无第三方依赖
# 在线段（真实 .eprj3 生成）另需：
#   1. 嘉立创 EDA 专业版桌面端 ≥4.1.118（lceda.cn / easyeda.com）并登录
#   2. 官方 easyeda-cli-skill: https://github.com/easyeda/easyeda-cli-skill
#   3. 任一 SKILL.md 兼容 Agent（Claude Code / pi / Codex 等）加载 skill/SKILL.md
```

## 测试案例（≥3，全部离线可复现，无需 EDA/登录/API Key）

统一入口：

```bash
python3 tests/run_all.py
# 预期输出: SUMMARY: ALL PASS (4 tests)
```

| 案例 | 命令 | 预期结果 |
| :--- | :--- | :--- |
| **T1** 许愿→规格/网表/BOM | `python3 tests/t1_schematic.py` | PASS：8 组断言（特性齐全/GPIO 锁定/栅极下拉/续流×3/硬件联锁/电源保护/位号唯一）；生成 `builds/t1/` |
| **T2** 增量改版约束锁定 | `python3 tests/t2_revision.py` | PASS：仅新增 C18/C19，锁定约束/GPIO/栅极网络零漂移，原器件逐一不变；`builds/t2/revision_report.json` |
| **T3** 缺陷注入门禁回归 | `python3 tests/t3_review_gate.py` | PASS：JP1 短路→R-JMP-01、DC 座干涉→R-MECH-01、天线铺铜→R-ANT-01、干净板 0 误报；`builds/t3_report.json` |
| **T4** 网表一致性回放 | `python3 tests/t4_netlist_parity.py` | PASS：真实 V4.2 双侧网表 46 网络/102 器件逐引脚 0 差异 |

在线段（需 EDA 客户端 + 登录）：

```bash
python3 -m tideforge build wishes/reef_ato.txt -o builds/t1 --schematic
# 预期: 可编辑 .eprj3 原理图 + ERC 报告（schematic_report.json）
# 桥接被占用时: TIDEFORGE_SESSION=<已存会话id> python3 -m tideforge build … --schematic
```

## 当前状态（滚动更新）

- [x] 2026-12-27 官方练习：555 呼吸灯板全流程 CLI 生成，DRC 0 违规，Gerber/BOM/PnP 导出 → `records/555-practice/`
- [x] 2026-12-27 R03.2 独立复核通过（ERC 0 / DRC 0 / 网表 0 差异）→ `records/ato-r032/`
- [x] 2026-12-28 完成赛事报名立项（AI Agent 赛道）
- [x] 2026-12-28 V4 原生复核：网表 0 差异；DRC 141 条定性（113 为规则模板问题）→ `records/ato-v4/`
- [x] 2026-12-28 V4.2 独立复核通过：DRC 0 / 46 网络 102 器件 0 差异 / 安全拓扑逐项核对 → `records/ato-v4.2/`
- [x] 2026-12-28 **V4.2 下单版复核通过并已下单打板**：网表与复核快照完全一致，过孔 171→181；工程快照+证据存档 `records/ato-v4.2/ordered_*`
- [x] 2026-12-28 V4.2 收尾：Schematic2/PCB2 空副本已删（最终导出包验证）；R28/R29 澄清为旧版位号（V4.2 电阻 R1–R27 全部连接正确）→ `records/ato-v4.2/final_export_20261228.zip`
- [x] 2026-12-28 W2 流水线：wish→spec/constraints/netlist/BOM 离线全通（60 器件/47 网络）；T1–T4 ALL PASS
- [x] 2026-12-28 审查门禁规则库（4 规则）+ 缺陷夹具 + 增量改版引擎 + Skill 交付形态
- [x] 模型运行记录：Qwen4 Max 已验证（`records/model-runs/`）；兼容矩阵待扩展
- [ ] 在线段 .eprj3 生成跑通（待登录恢复 + 桥接空闲）
- [x] V4.2 圆孔出线外壳试装 01 已归档，裸板与壳体的 CAD 装配检查通过。 [打印文件与装配说明](records/ato-v4.2/enclosure/圆孔出线_试装01/打印与装配.md)
- [x] V4.2 PCB 和元件均已下单。首样计划采用成品防水盒，原 3D 打印外壳采购已取消。 [首样试装与上电检查清单](records/ato-v4.2/首样试装与上电检查清单.md)
- [ ] 首样机械试装：核对开发板排距及针脚，底板排距为 25.40 mm。按实际防水盒检查固定、合盖净空、进线密封和带载温升。 [开发板排距复核](records/ato-v4.2/enclosure/圆孔出线_试装01/审查报告.md)
- [ ] 板子到货后焊接并完成首样电气实测（限流上电、电压链、误开、泵电流、Wi-Fi 瞬态、VGS/VDS 尖峰）与真实水箱演示
- [ ] W3：Layout Gen + 固件生成
- [ ] 多模型兼容实测 ≥4 家
- [ ] 实物打样 + 真实水箱演示视频
- [ ] oshwhub 开源工程上架

## 目录结构

```
skill/SKILL.md          Agent Skill 交付形态（工作流 + CLI 硬约束 11 条）
tideforge/              工作流包
  wish_parser.py        许愿→规格/约束锁
  netlist.py            V4 实测电路模板实例化
  part_selector.py      BOM（catalog 离线 / live 实搜）
  eda_cli.py            嘉立创 CLI 封装
  schematic_gen.py      .eprj3 原理图生成
  review_gate.py        审查门禁规则库
  revision.py           增量改版 + 约束断言
  domain/reef_ato.md    领域知识包
tests/                  T1–T4 + run_all（离线可复现）
fixtures/               缺陷夹具（V2.0 真实缺陷）+ V4.2 网表回放
changes/                增量改版指令样例
wishes/                 许愿输入样例
builds/                 生成产物（spec/netlist/BOM/报告）
records/                真实运行记录
  555-practice/         官方练习产物
  ato-r032/ ato-v4/ ato-v4.2/   各版复核报告 + 产物
  model-runs/           模型运行记录 + 兼容性矩阵
docs/                   立项文档 / 交接报告 / 开发日志
```

## 演示视频

（制作中，W6 里程碑；发布后此处补链接，简介含 #嘉立创EDA AI生态热身赛）

## 许可

代码 Apache-2.0；硬件设计 CERN-OHL-S-2.0；文档 CC-BY-4.0。
