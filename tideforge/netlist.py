"""Netlist：特性清单 → 电路模板实例化 → netlist.json（器件/封装/引脚→网络）。

模板源自 V4 实测设计（records/ato-v4/），按角色参数化。
器件条目: {ref, role, value, lcsc, footprint, pins: {pin: net}, place: [x, y]}
"""
from __future__ import annotations

# 系统库搜索词（Part Selector 用；lcsc 为目录默认值，live 搜索可覆盖）
CATALOG = {
    "devkit_left":   {"search": "ESP32-S3-DevKitC-1", "lcsc": None, "footprint": "DEVKIT_1X22"},
    "devkit_right":  {"search": "ESP32-S3-DevKitC-1", "lcsc": None, "footprint": "DEVKIT_1X22"},
    "nmos_dpak":     {"search": "AOD4184A", "lcsc": "C99124", "footprint": "TO-252"},
    "gate_driver":   {"search": "TC4427ACOA", "lcsc": "C636886", "footprint": "SOIC-8"},
    "buck_5v":       {"search": "XL1509-5.0E1", "lcsc": "C61063", "footprint": "SOIC-8"},
    "schmitt_inv":   {"search": "SN74LVC1G14", "lcsc": "C7835", "footprint": "SOT-23-5"},
    "buffer":        {"search": "SN74LVC1G17", "lcsc": "C7836", "footprint": "SOT-23-5"},
    "and2":          {"search": "SN74LVC1G08", "lcsc": "C7666", "footprint": "SOT-23-5"},
    "fuse_2a":       {"search": "0454002.MR", "lcsc": "C179005", "footprint": "2410"},
    "tvs_15a":       {"search": "SMAJ15A", "lcsc": "C152121", "footprint": "SMA"},
    "esd_5v":        {"search": "PESD5V0S1BA", "lcsc": "C720096", "footprint": "SOD-323"},
    "zener_15v":     {"search": "BZT52C15", "lcsc": "C699210", "footprint": "SOD-123"},
    "schottky_3a":   {"search": "SS34", "lcsc": "C8678", "footprint": "SMA"},
    "pmos_40v":      {"search": "DMP4015SK3", "lcsc": "C513222", "footprint": "TO-252"},
    "r_47":          {"search": "47R 0805 1%", "lcsc": "C17714", "footprint": "0805"},
    "r_10k":         {"search": "10k 0805 1%", "lcsc": "C17414", "footprint": "0805"},
    "r_4k7":         {"search": "4.7k 0805 1%", "lcsc": "C17673", "footprint": "0805"},
    "r_1k":          {"search": "1k 0805 1%", "lcsc": "C17513", "footprint": "0805"},
    "c_100n":        {"search": "100nF 0805 X7R", "lcsc": "C49678", "footprint": "0805"},
    "c_10u":         {"search": "10uF 0805 X5R", "lcsc": "C15850", "footprint": "0805"},
    "led_any":       {"search": "LED 0805 红", "lcsc": None, "footprint": "0805"},
    "ind_68u":       {"search": "SMDRI127-680MT", "lcsc": "C9907", "footprint": "1270"},
    "cap_pol_470":   {"search": "EEUFR1V471", "lcsc": "C178715", "footprint": "D10"},
    "cap_pol_220":   {"search": "EEUFR1V221", "lcsc": "C264063", "footprint": "D8"},
    "switch_spst":   {"search": "SS-12D16L3R", "lcsc": "C843368", "footprint": "SW-TH"},
    "pad_2":         {"search": "XH2.54 2A 卧贴", "lcsc": None, "footprint": "XH2.54-2A"},
    "pad_3":         {"search": "XH2.54 3A 卧贴", "lcsc": None, "footprint": "XH2.54-3A"},
    "jumper_2":      {"search": "排针 1x2 2.54", "lcsc": None, "footprint": "HDR1X2"},
    "jumper_3":      {"search": "排针 1x3 2.54", "lcsc": None, "footprint": "HDR1X3"},
    "hole_m3":       {"search": None, "lcsc": None, "footprint": "M3_NPTH"},
}

# 引脚语义（按系统库符号 pin 序，实例化时由 schematic_gen 用 getGeometry 校正）
PINS = {
    "nmos_dpak": {"G": "1", "D": "2", "S": "3"},
    "gate_driver": {"IN1": "1", "IN2": "2", "GND": "3", "OUT1": "7", "OUT2": "6", "VDD": "8"},
    "buffer": {"IN": "2", "GND": "3", "OUT": "4", "VCC": "5"},
    "schmitt_inv": {"IN": "2", "GND": "3", "OUT": "4", "VCC": "5"},
    "and2": {"A": "1", "B": "2", "Y": "4", "GND": "3", "VCC": "5"},
    "buck_5v": {"VIN": "1", "SW": "2", "GND_OUT": "3", "FB": "4", "GND": "5"},
    "diode": {"A": "1", "K": "2"},
    "led": {"A": "1", "K": "2"},
    "resistor": {"1": "1", "2": "2"},
    "cap": {"1": "1", "2": "2"},
    "inductor": {"1": "1", "2": "2"},
}

DEVKIT_L = {str(i): n for i, n in enumerate([
    "+3V3", "+3V3", "", "GPIO4_VALVE", "GPIO5_OPT", "GPIO6_FLT", "GPIO7_TEMP",
    "GPIO15_PUMP1", "GPIO16_PUMP2", "GPIO17_AUX", "GPIO18_HIGH", "", "", "", "", "", "", "", "", "",
    "+5V", "GND"], start=1)}
DEVKIT_R = {"1": "GND", "21": "GND", "22": "GND"}


def _dev(ref, role, value, pins, place):
    cat = CATALOG[role]
    return {"ref": ref, "role": role, "value": value, "lcsc": cat["lcsc"],
            "footprint": cat["footprint"], "pins": pins, "place": place}


def build_netlist(features: dict) -> dict:
    """特性清单 → 完整 netlist（dict: devices + meta）。"""
    d: list[dict] = []
    x0, y0 = 200, 150  # 布局起点（0.01in 单位，10=栅格）

    # 主控排母
    d.append(_dev("J1", "devkit_left", "ESP32-S3-DevKitC-1 LEFT", DEVKIT_L, [x0, y0]))
    d.append(_dev("J2", "devkit_right", "ESP32-S3-DevKitC-1 RIGHT", DEVKIT_R, [x0 + 250, y0]))

    # 电源输入：母座→SW1→Q5 防反接→F1→+12V
    x = x0
    d.append(_dev("J3", "pad_2", "12V PANEL JACK", {"1": "VIN_RAW", "2": "GND"}, [x, y0 + 400])); x += 150
    d.append(_dev("SW1", "switch_spst", "POWER SW", {"1": "VIN_RAW", "2": "VIN_SW", "3": ""}, [x, y0 + 400])); x += 150
    d.append(_dev("Q5", "pmos_40v", "DMP4015SK3 (REV PROTECT)", {"1": "REV_GATE", "2": "VIN_RAW", "3": "VIN_SW"}, [x, y0 + 400])); x += 150
    d.append(_dev("R22", "r_10k", "10k G-S", {"1": "REV_GATE", "2": "VIN_SW"}, [x, y0 + 400])); x += 150
    d.append(_dev("F1", "fuse_2a", "2A SLO-BLO", {"1": "VIN_SW", "2": "VIN_FUSED"}, [x, y0 + 400])); x += 150
    d.append(_dev("D5", "tvs_15a", "SMAJ15A", {"1": "GND", "2": "+12V"}, [x, y0 + 400])); x += 150
    d.append(_dev("C1", "cap_pol_470", "470uF/35V", {"1": "+12V", "2": "GND"}, [x, y0 + 400])); x += 150
    d.append(_dev("C2", "c_100n", "100nF", {"1": "+12V", "2": "GND"}, [x, y0 + 400]))

    # Buck 5V（XL1509：VIN/SW/OUT/GND/FB 固定内阻分压版）
    x += 200
    d.append(_dev("U1", "buck_5v", "XL1509-5.0E1", {"1": "+12V", "2": "BUCK_SW", "3": "GND", "4": "BUCK_SW", "5": "GND"}, [x, y0 + 400]))
    d.append(_dev("L1", "ind_68u", "68uH/2.1A", {"1": "BUCK_SW", "2": "BUCK_5V"}, [x + 150, y0 + 400]))
    d.append(_dev("C9", "cap_pol_220", "220uF/35V", {"1": "BUCK_5V", "2": "GND"}, [x + 300, y0 + 400]))
    d.append(_dev("C3", "c_10u", "10uF/50V", {"1": "+12V", "2": "GND"}, [x + 450, y0 + 400]))
    d.append(_dev("C4", "c_10u", "10uF", {"1": "BUCK_5V", "2": "GND"}, [x + 600, y0 + 400]))

    # 功率开关 ×N：阀 + 泵1 + 泵2 (+扩展)
    loads = []
    if features.get("补水阀", "无").startswith("有"):
        loads.append(("VALVE", "GPIO4_VALVE", "GATE_VALVE", "VALVE_DRAIN", "DRV5_VALVE", "J4", "J5"))
    if "双泵" in features.get("水泵", "") or "单泵" == features.get("水泵", ""):
        loads.append(("P1", "GPIO15_PUMP1", "GATE_P1", "PUMP1_DRAIN", "DRV5_P1", "J11", "J12"))
    if "双泵" in features.get("水泵", ""):
        loads.append(("P2", "GPIO16_PUMP2", "GATE_P2", "PUMP2_DRAIN", "DRV5_P2", "J13", "J14"))
    if features.get("扩展负载", "").startswith("有"):
        loads.append(("AUX", "GPIO17_AUX", "GATE_AUX", "AUX_DRAIN", "DRV5_AUX", "J18", "J19"))

    y = y0 + 700
    d.append(_dev("U6", "gate_driver", "TC4427A", {"IN1": loads[0][1] if loads else "", "IN2": loads[1][1] if len(loads) > 1 else "",
               "GND": "GND", "OUT1": loads[0][4] if loads else "", "OUT2": loads[1][4] if len(loads) > 1 else "", "VDD": "BUCK_5V"}, [x0, y]))
    d.append(_dev("U7", "gate_driver", "TC4427A", {"IN1": loads[2][1] if len(loads) > 2 else "", "IN2": loads[3][1] if len(loads) > 3 else "",
               "GND": "GND", "OUT1": loads[2][4] if len(loads) > 2 else "", "OUT2": loads[3][4] if len(loads) > 3 else "", "VDD": "BUCK_5V"}, [x0 + 200, y]))
    di = 1
    for i, (tag, gpio, gate, drain, drv5, pos_pad, neg_pad) in enumerate(loads):
        u = "U6" if i < 2 else "U7"
        out_pin = "OUT1" if i % 2 == 0 else "OUT2"
        d.append(_dev(f"Q{di}", "nmos_dpak", "AOD4184A", {"G": gate, "D": drain, "S": "GND"}, [x0 + 400 + i * 300, y]))
        d.append(_dev(f"R{di}x", "r_47", "47R", {"1": f"{u}.{out_pin}", "2": gate}, [x0 + 480 + i * 300, y]))
        d.append(_dev(f"R{di}y", "r_10k", "10k", {"1": gate, "2": "GND"}, [x0 + 560 + i * 300, y]))
        d.append(_dev(f"D{di}f", "schottky_3a", "SS34", {"1": drain, "2": "+12V"}, [x0 + 640 + i * 300, y]))
        d.append(_dev(pos_pad, "pad_2", f"{tag} +", {"1": "+12V", "2": ""}, [x0 + 720 + i * 300, y]))
        d.append(_dev(neg_pad, "pad_2", f"{tag} -", {"1": drain, "2": ""}, [x0 + 800 + i * 300, y]))
        di += 1

    # 传感器输入（每路：pad→RC→74LVC→GPIO）
    y += 400
    sens = []
    if features.get("光电液位", "").startswith("有"):
        sens.append(("OPT", "J8", "GPIO5_OPT", "buffer", "OPT_VCC"))
    if features.get("浮子", "") != "无":
        sens.append(("FLT", "J6", "GPIO6_FLT", "schmitt_inv", ""))
        sens.append(("HIGH", "J20", "GPIO18_HIGH", "schmitt_inv", ""))
    for si, (tag, pad, gpio, gate_kind, vcc_net) in enumerate(sens):
        d.append(_dev(pad, "pad_3" if tag == "OPT" else "pad_2", f"{tag} SENSOR", {"1": vcc_net or f"{tag}_SIG", "2": "GND" if tag == "OPT" else f"{tag}_SIG", "3": f"{tag}_SIG" if tag == "OPT" else ""}, [x0, y]))
        d.append(_dev(f"R{tag}1", "r_1k", "1k", {"1": f"{tag}_SIG", "2": f"{tag}_FILT"}, [x0 + 150, y]))
        d.append(_dev(f"C{tag}1", "c_100n", "100nF", {"1": f"{tag}_FILT", "2": "GND"}, [x0 + 230, y]))
        d.append(_dev(f"U{8 + si}", gate_kind, "74LVC", {"IN": f"{tag}_FILT", "GND": "GND", "OUT": gpio, "VCC": "+3V3"}, [x0 + 310, y]))
        y += 150

    # 高位联锁：HIGH_OK = NOT(HIGH) AND ...（AND 切断 REFILL_DRV/VALVE_DRV）
    if features.get("浮子", "") != "无":
        d.append(_dev("U4", "and2", "74LVC1G08", {"A": "HIGH_OK", "B": "REFILL_DRV", "Y": "PUMP2_EN", "GND": "GND", "VCC": "+3V3"}, [x0 + 700, y]))
        d.append(_dev("U5", "and2", "74LVC1G08", {"A": "HIGH_OK", "B": "VALVE_DRV", "Y": "VALVE_EN", "GND": "GND", "VCC": "+3V3"}, [x0 + 850, y]))

    # 温度
    if features.get("温度", "") != "无":
        d.append(_dev("J15", "pad_3", "TEMP", {"1": "+3V3", "2": "GND", "3": "TEMP_DQ"}, [x0 + 1000, y]))
        d.append(_dev("R7t", "r_4k7", "4.7k", {"1": "TEMP_DQ", "2": "+3V3"}, [x0 + 1150, y]))

    # 状态 LED ×4 + 电源 LED
    y += 250
    for i, net in enumerate(["LED1_A", "LED2_A", "LED3_A", "LED4_A"]):
        d.append(_dev(f"LED{i+1}", "led_any", "STATUS LED", {"1": net, "2": "GND"}, [x0 + i * 120, y]))
        d.append(_dev(f"RL{i+1}", "r_1k", "1k", {"1": "+3V3", "2": net}, [x0 + 480 + i * 120, y]))

    # 3V3 轨（来自 DevKit）+ 去耦
    d.append(_dev("C10", "c_100n", "100nF", {"1": "+3V3", "2": "GND"}, [x0 + 1000, y]))

    return {"schema": "tideforge-netlist/1", "devices": d,
            "meta": {"generator": "tideforge 0.1.0", "features": features}}