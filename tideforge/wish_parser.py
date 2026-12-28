"""Wish Parser：自然语言许愿 → spec.md + constraints.lock.json + 特性清单。

W2 采用确定性规则解析（replay 可复现，无需 API Key）；LLM 辅助解析在后续周接入。
"""
from __future__ import annotations
import re
import json
from dataclasses import dataclass, field, asdict


@dataclass
class Spec:
    wish: str
    features: dict = field(default_factory=dict)
    gpio: dict = field(default_factory=dict)
    board: dict = field(default_factory=dict)
    safety: list = field(default_factory=list)

    def to_markdown(self) -> str:
        lines = ["# 规格书（自动生成）", "", "## 原始许愿", "", "> " + self.wish.strip().replace("\n", "  "), "", "## 特性清单", ""]
        for k, v in self.features.items():
            lines.append(f"- **{k}**: {v}")
        lines += ["", "## GPIO 分配（锁定）", "", "| GPIO | 功能 |", "| :-- | :-- |"]
        for g, f_ in self.gpio.items():
            lines.append(f"| {g} | {f_} |")
        lines += ["", "## 结构", ""]
        for k, v in self.board.items():
            lines.append(f"- {k}: {v}")
        lines += ["", "## 失效安全", ""]
        for s in self.safety:
            lines.append(f"- {s}")
        return "\n".join(lines) + "\n"


DEFAULT_GPIO = {
    "GPIO4": "12V 常闭电磁阀（高电平开阀）",
    "GPIO5": "光电液位传感器（滤波+缓冲后）",
    "GPIO6": "普通浮子开关（干接点）",
    "GPIO7": "DS18B20 温度（1-Wire）",
    "GPIO15": "水泵1 排水（低侧）",
    "GPIO16": "水泵2 补水（低侧）",
    "GPIO17": "扩展负载（低侧）",
    "GPIO18": "高位浮子（硬件联锁源）",
}

DEFAULT_BOARD = {
    "外形": "98×98mm 双层 FR-4 1.6mm 1oz",
    "主控": "ESP32-S3-DevKitC-1 直插（2×22 排母，行距 25.40mm）",
    "出线": "全部外部焊盘同侧排列，1.2mm 孔 / 2.6mm 盘，丝印双语",
    "天线": "上边缘开槽，周边 ≥15mm 无铜无金属",
    "安装": "4×M3 NPTH 3.2mm，孔周 3.2mm 禁铜",
}

DEFAULT_SAFETY = [
    "所有功率输出栅极与驱动输入 10k 下拉，上电/复位/高阻默认全关",
    "感性负载本地续流（SS34/SMAJ 级），阴极接正、阳极接漏",
    "高位浮子正常闭合，断开经硬件 AND 联锁切断阀与补水泵，不得软件旁路",
    "传感器信号一律 RC 滤波 + 74LVC 整形后进 GPIO；探头电源轨禁止直连 GPIO",
    "12V 输入：防反接 P-MOS + 2A 慢熔 + TVS；禁止 via-in-pad",
    "USB 调试前断 12V（二极管隔离 + 维护跳线）",
]


def parse_wish(text: str) -> Spec:
    """规则解析：关键词 → 特性开关。未提及的取领域默认值并显式标注。"""
    t = text.lower()
    spec = Spec(wish=text, gpio=dict(DEFAULT_GPIO), board=dict(DEFAULT_BOARD), safety=list(DEFAULT_SAFETY))
    f = spec.features
    f["主控"] = "ESP32-S3-DevKitC-1 直插（默认）"
    f["补水阀"] = "有（关键词命中）" if re.search(r"阀|valve", t) else "无"
    pumps = len(re.findall(r"泵|pump", t))
    f["水泵"] = ("双泵互锁（排水+补水）" if pumps >= 2 or re.search(r"换水|排水.*补水|补水.*排水", t)
               else ("单泵" if pumps else "无"))
    f["扩展负载"] = "有（GPIO17）" if re.search(r"扩展|aux", t) else "无"
    f["光电液位"] = "有（RC+缓冲）" if re.search(r"光电|液位", t) else "无"
    f["浮子"] = "普通浮子 + 独立高位浮子（硬件联锁）" if re.search(r"浮子|高位|float", t) else "无"
    f["温度"] = "DS18B20 1-Wire" if re.search(r"温度|ds18|temp", t) else "无"
    f["电源"] = "12V 输入 + 5V Buck（XL1509）" if re.search(r"12v|降压|buck", t) else "12V 输入 + 5V Buck（默认）"
    f["usb_isolation"] = bool(re.search(r"usb", t))
    return spec


def constraints_lock(spec: Spec) -> dict:
    """锁定约束：改版时必须逐条断言不漂移。"""
    return {
        "schema": "tideforge-constraints/1",
        "gpio_map": spec.gpio,
        "row_spacing_mm": 25.40,
        "antenna_keepout_mm": 15,
        "fail_safe": ["gate_pulldown_10k", "freewheel_local", "high_float_hw_interlock",
                      "sensor_rc_schmitt", "default_all_off"],
        "power": {"main_min_width_mm": 1.0, "drain_min_width_mm": 1.0, "fuse_a": 2,
                  "reverse_polarity": "p-mos", "via_in_pad": False},
        "forbidden": ["5v_probe_direct_to_gpio", "software_only_high_level_protection",
                      "jumper_common_tied_to_rail"],
    }