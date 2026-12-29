# 模型运行记录：Qwen4 Max（阿里云通义千问）

> 赛事要求：使用模型的作品须提供可复现运行记录，注明模型名称及版本、测试样例、预期结果、运行命令。

## 模型信息

| 项 | 值 |
| :--- | :--- |
| 厂商 | 阿里云（通义千问 Qwen） |
| 模型 | Qwen4 Max（id: `qwen4-max`） |
| 接入方式 | Agent 宿主 pi（provider: qwen-token-plan-individual-cn），加载 SKILL.md 技能 |
| 运行环境 | macOS arm64 · lceda-pro 4.1.140 · Python 3.9 |
| 验证日期 | 2026-12-26 ～ 2026-12-28 |

## 运行样例与结果

### 样例 1：官方练习（555 呼吸灯板，端到端）

- 输入：赛事练习提示词"做一块锂电池供电的 555 呼吸灯板，要能 Type-C 充电"
- 命令：`lceda-pro open/invoke`（Source API 放置 29 器件 + 77 stub/标签 + 板框 Polyline + 标准引擎布线 + DRC 闭环修复）
- 预期：可编辑 .eprj3 + ERC 通过 + DRC 0 违规 + Gerber/BOM/PnP
- 实际：✅ 全部达成（DRC 263→7→0）；产物 `records/555-practice/`

### 样例 2：V4.2 独立复核（只读）

- 输入：用户已完成的 v4.2 工程
- 命令：复用 GUI 会话 invoke `sch_Drc.check` / `pcb_Drc.checkDetailed` / 双侧 `getNetlistFile('JLCEDA')` diff
- 预期：ERC 0 error、DRC 0、网表逐引脚一致
- 实际：✅ 0 error / 0 违规 / 46 网络 102 器件 0 差异；安全拓扑逐项核对通过；`records/ato-v4.2/`

### 样例 3：W2 流水线（本工作流自身）

- 输入：`wishes/reef_ato.txt`
- 命令：`python -m tideforge build wishes/reef_ato.txt -o builds/t1` + `python tests/run_all.py`
- 预期：spec/constraints/netlist/BOM 生成；T1–T4 全 PASS
- 实际：✅ 60 器件/47 网络；4 tests ALL PASS（含 T2 抓出并修复位号冲突 bug 的真实迭代）

## 复现

```bash
git clone https://github.com/sdtimer/tideforge && cd tideforge
python3 tests/run_all.py        # 离线，无需模型/EDA，预期 ALL PASS (4 tests)
# 在线段需嘉立创 EDA 桌面端 + 登录 + 任一 SKILL.md 兼容 Agent 加载 skill/SKILL.md
```

## 兼容性状态

当前已实测验证 **1 家厂商**（阿里云 Qwen）。其余厂商（Anthropic/OpenAI/DeepSeek/Google/Moonshot 等）
待同一作品版本 + 同一组测试样例实测后补入 `compatibility_matrix.json`。