# 立项目标验收表

> 评审对照用。每行：目标 → 证据路径 → 状态。

| ID | 目标 | 验收判据 | 证据 | 状态 |
| :--- | :--- | :--- | :--- | :--- |
| G0 | 报名前环境验证（官方练习） | 555 呼吸灯板全流程 CLI 生成，DRC 0 违规，制造文件可下载 | `records/555-practice/`（Gerber/BOM/PnP/PDF/SCH.png + 会话记录） | ✅ 完成 |
| G1 | 许愿→规格/选型/约束锁 | spec.md + BOM.csv + constraints.lock.json 生成且字段齐全 | `tests/t1` | ⬜ |
| G2 | CLI 生成可编辑 .eprj3 | 原理图+PCB 在嘉立创 EDA 打开可编辑；ERC/DRC 0 error | `tests/t1`、`builds/` | ⬜ |
| G3 | 审查门禁 ≥6 类检查 | 规则库执行报告；3 个缺陷夹具全部命中 | `tests/t3` | 🔨（规则知识已沉淀，见 docs/开发日志） |
| G4 | 增量改版锁定约束零漂移 | revision_report.md 断言全绿 | `tests/t2` | ⬜ |
| G5 | ESPHome 固件生成 | esphome config 通过；互锁/超时/ALWAYS_OFF 断言 | `tests/t5` | ⬜ |
| G6 | 实物验证 | 真实水箱演示视频（补水/互锁/异常关断） | 视频链接 | ⬜ |
| G7 | ≥3 可运行测试 + 复现说明 | replay 模式评委无 Key 可跑 | `tests/` | ⬜ |
| G8 | 多模型兼容 ≥4 家 | compatibility_matrix.json | `tests/t4`、`records/` | ⬜ |
| G9 | 演示视频 + 话题 + 开源上架 | B站视频含 #嘉立创EDA AI生态热身赛；oshwhub 工程页 | 链接 | ⬜ |