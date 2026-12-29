# TideForge 潮汐工坊

> 海缸控制器"许愿式"AI 硬件开发工作流 —— 从一句产品构想到可编辑的嘉立创 EDA 工程、闭环审查、增量改版与 ESPHome 固件。

#嘉立创EDA AI生态热身赛

## 这是什么

面向水族（海缸）自动补水/换水控制器的 AI 硬件开发工作流（Agent Skill + Workflow），基于嘉立创 EDA 专业版桌面端 CLI 与 `.eprj3` 工程格式：

```
一句许愿 → 规格书/选型/约束锁 → .eprj3 原理图 → .eprj3 PCB → 审查门禁 → 增量改版 → 固件 → 制造文件
```

- **目标用户**：想 DIY 可靠水族控制器的鱼友；想把硬件开发交给 AI 工作流的开发者
- **解决的问题**：海缸补水换水 DIY 门槛高（画板、安全设计、固件），已有方案缺失效安全与闭环验证
- **验收载体**：ESP32-S3 海缸 ATO/换水控制底板（真实项目驱动）

## 当前状态（滚动更新）

- [x] 2026-12-27 官方练习任务完成：555 呼吸灯板（锂电 + Type-C 充电），全流程 CLI 生成，DRC 0 违规，Gerber/BOM/PnP 已导出 → `records/555-practice/`
- [x] 2026-12-27 ATO 海缸板 R03.2 独立复核通过：ERC 0 error、DRC 0 违规、双侧网表逐引脚一致、制造文件齐备 → `records/ato-r032/`
- [x] 2026-12-28 完成赛事报名立项（AI Agent 赛道）
- [x] 2026-12-28 ATO V4（98×98mm）嘉立创原生复核：网表 45 网络/220 引脚 0 差异、ERC 0 error；DRC 141 条待修（113 条为 viaSize 规则模板不匹配）→ `records/ato-v4/`
- [x] 2026-12-28 V4.2 独立复核通过：ERC 0 error、DRC 0 违规、46网络/102器件网表 0 差异、安全拓扑逐项核对（高位联锁/断线安全/防反接/续流/USB隔离）→ `records/ato-v4.2/`
- [ ] 打样准备：清 R28/R29 疑点 + 空副本 + BOM 补全 → 下单
- [x] 2026-12-28 W2 代码链路：wish→spec/constraints/netlist/BOM 离线全通（60器件/47网络），tests/t1 七组断言 PASS；原理图在线生成待登录恢复（`--schematic` 一条命令续跑）
- [x] 立项设计文档 → `docs/立项设计文档.md`
- [ ] Wish Parser / 领域知识包
- [ ] Schematic Gen / Layout Gen
- [ ] Review Gate 规则库（含 555 练习与 ATO V2.0 审查沉淀）
- [ ] Revision Engine + 约束锁定
- [ ] 测试案例 T1–T5
- [ ] 海缸板端到端生成 + 实物验证

## 快速开始（练习复现）

前置：嘉立创 EDA 专业版桌面端 ≥4.1.118（lceda.cn / easyeda.com），官方 easyeda-cli-skill。

```bash
# 1. 检测客户端
bash ~/.claude/skills/easyeda-cli/scripts/detect-easyeda-cli.sh --text

# 2. 打开工程（本仓库练习产物对应源工程）
LCEDA-Pro open --path "~/Documents/LCEDA-Pro/projects/555呼吸灯-锂电-TypeC/555呼吸灯-锂电-TypeC.eprj3"
```

## 目录结构

```
docs/       立项文档、开发日志
records/    真实运行记录（练习会话、导出产物、多模型矩阵）
wishes/     许愿输入样例
changes/    增量改版指令样例
tideforge/  工作流包（domain/templates/rules）
tests/      测试案例（replay + live）
fixtures/   缺陷注入夹具
builds/     生成的 .eprj3 与导出物
```

## 许可

代码 Apache-2.0；硬件设计 CERN-OHL-S-2.0；文档 CC-BY-4.0。