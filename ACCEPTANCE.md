# 立项目标验收表

> 评审对照用。每行：目标 → 证据路径 → 状态。

| ID | 目标 | 验收判据 | 证据 | 状态 |
| :--- | :--- | :--- | :--- | :--- |
| G0 | 报名前环境验证（官方练习） | 555 呼吸灯板全流程 CLI 生成，DRC 0 违规，制造文件可下载 | `records/555-practice/` | ✅ |
| G1 | 许愿→规格/选型/约束锁 | spec.md + BOM.csv + constraints.lock.json 生成且字段齐全 | `tests/t1_schematic.py`、`builds/t1/` | ✅ |
| G2 | CLI 生成可编辑 .eprj3 | 原理图+PCB 在嘉立创 EDA 打开可编辑；ERC/DRC 0 error | 代码就绪 `schematic_gen.py`；在线段待登录恢复 | 🔶 |
| G3 | 审查门禁 ≥6 类检查 | 规则库执行报告；缺陷夹具全部命中 | `tests/t3_review_gate.py`（4 规则+网表一致性=5 类）、`builds/t3_report.json` | 🔶（4+1 类，目标 6） |
| G4 | 增量改版锁定约束零漂移 | revision_report 断言全绿 | `tests/t2_revision.py`、`builds/t2/` | ✅ |
| G5 | ESPHome 固件生成 | esphome config 通过；互锁/超时/ALWAYS_OFF 断言 | W4 里程碑 | ⬜ |
| G6 | 实物验证 | 真实水箱演示视频（补水/互锁/异常关断） | **V4.2 PCB 和元件已下单**，快照 `records/ato-v4.2/ordered_project_snapshot.zip`。先核对开发板排距和引脚，完成焊接、台架测试、防水盒装配及合盖带载复测，再做水箱演示。 [开发板排距复核](records/ato-v4.2/enclosure/圆孔出线_试装01/审查报告.md) [首样试装与上电检查清单](records/ato-v4.2/首样试装与上电检查清单.md) | 🔶 |
| G7 | ≥3 可运行测试 + 复现说明 | 评委无 Key 可跑 | `tests/run_all.py`（4 tests ALL PASS）+ README 安装/命令/预期 | ✅ |
| G8 | 多模型兼容 ≥4 家 | compatibility_matrix.json 实测 ≥4 | `records/model-runs/`（当前 1 家已验证） | 🔶 |
| G9 | 演示视频 + 话题 + 开源上架 | B站视频含话题；oshwhub 工程页 | README 已含话题；视频/上架待 W6 | 🔶 |

## 真实工程验证链（差异化证据）

V2.0 KiCad 审查发现 8 类缺陷 → R03.2 整改复核通过 → V4 原生复核 141 条定性 →
V4.2 修复链 2605→7→**0**，独立复核确认 + 安全拓扑逐项核对。
缺陷已固化为 T3 回归夹具，证明门禁可复现抓出真实事故模式。
