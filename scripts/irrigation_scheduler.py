#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
灌溉调度计算脚本

基于 FAO 彭曼-蒙特斯简化方法，计算作物需水量和灌溉计划。
根据土壤类型、天气条件、作物生长阶段等因素，提供科学的灌溉建议。

用法:
    python irrigation_scheduler.py --crop 番茄 --stage flowering --soil loam \
        --rainfall 5 --temp-high 32 --temp-low 22 --humidity 60
    python irrigation_scheduler.py --crop 水稻 --stage tillering --soil clay --json
"""

import argparse
import json
import sys
from datetime import datetime, timedelta
from typing import Dict, Optional


# ==================== 作物系数（Kc）数据库 ====================

# 参考 FAO-56 作物系数表，根据中国实际情况调整
# Kc 值反映不同作物和生长期的蒸散发特征
CROP_COEFFICIENTS = {
    "水稻": {
        "initial": 1.05,      # 苗期/移栽初期
        "development": 1.15,   # 分蘖期
        "mid_season": 1.20,    # 拔节-抽穗期
        "late_season": 0.90,   # 灌浆-成熟期
        "default": 1.10,
    },
    "小麦": {
        "initial": 0.35,
        "development": 0.75,
        "mid_season": 1.15,
        "late_season": 0.40,
        "default": 0.75,
    },
    "玉米": {
        "initial": 0.35,
        "development": 0.75,
        "mid_season": 1.15,
        "late_season": 0.60,
        "default": 0.80,
    },
    "大豆": {
        "initial": 0.35,
        "development": 0.75,
        "mid_season": 1.10,
        "late_season": 0.55,
        "default": 0.75,
    },
    "棉花": {
        "initial": 0.35,
        "development": 0.75,
        "mid_season": 1.15,
        "late_season": 0.70,
        "default": 0.80,
    },
    "番茄": {
        "initial": 0.60,
        "development": 0.85,
        "mid_season": 1.15,
        "late_season": 0.80,
        "default": 0.90,
    },
    "黄瓜": {
        "initial": 0.60,
        "development": 0.85,
        "mid_season": 1.00,
        "late_season": 0.75,
        "default": 0.85,
    },
    "辣椒": {
        "initial": 0.60,
        "development": 0.85,
        "mid_season": 1.05,
        "late_season": 0.90,
        "default": 0.85,
    },
    "白菜": {
        "initial": 0.50,
        "development": 0.75,
        "mid_season": 0.95,
        "late_season": 0.85,
        "default": 0.80,
    },
    "萝卜": {
        "initial": 0.45,
        "development": 0.70,
        "mid_season": 0.90,
        "late_season": 0.75,
        "default": 0.70,
    },
    "马铃薯": {
        "initial": 0.45,
        "development": 0.75,
        "mid_season": 1.10,
        "late_season": 0.75,
        "default": 0.80,
    },
    "花生": {
        "initial": 0.40,
        "development": 0.70,
        "mid_season": 1.05,
        "late_season": 0.60,
        "default": 0.75,
    },
    "油菜": {
        "initial": 0.35,
        "development": 0.70,
        "mid_season": 1.05,
        "late_season": 0.50,
        "default": 0.70,
    },
    "苹果": {
        "initial": 0.45,
        "development": 0.70,
        "mid_season": 0.95,
        "late_season": 0.65,
        "default": 0.75,
    },
    "柑橘": {
        "initial": 0.45,
        "development": 0.65,
        "mid_season": 0.85,
        "late_season": 0.65,
        "default": 0.70,
    },
}

# 生长期名称映射（中文 -> 英文阶段键）
STAGE_MAPPING = {
    "苗期": "initial", "出苗期": "initial", "幼苗期": "initial", "移栽期": "initial",
    "分蘖期": "development", "拔节期": "development", "返青期": "development",
    "开花期": "mid_season", "结果期": "mid_season", "膨大期": "mid_season",
    "灌浆期": "late_season", "成熟期": "late_season", "收获期": "late_season",
    "抽穗期": "mid_season", "坐果期": "mid_season", "结荚期": "mid_season",
    "初花期": "mid_season", "盛花期": "mid_season", "末花期": "late_season",
    "包心期": "mid_season", "肉质根膨大期": "mid_season",
    "现蕾期": "development", "吐絮期": "late_season",
}


# ==================== 土壤特性参数 ====================

# 不同土壤类型的持水特性和灌溉效率
SOIL_PROPERTIES = {
    "sandy": {
        "name": "沙质土",
        "field_capacity": 0.12,     # 田间持水量（体积含水量）
        "wilting_point": 0.04,      # 凋萎点
        "infiltration_rate": 50,    # 入渗速率 mm/h
        "irrigation_efficiency": 0.70,  # 灌溉效率
        "drainage": "fast",         # 排水速度
    },
    "loam": {
        "name": "壤土",
        "field_capacity": 0.25,
        "wilting_point": 0.10,
        "infiltration_rate": 25,
        "irrigation_efficiency": 0.80,
        "drainage": "moderate",
    },
    "clay": {
        "name": "黏土",
        "field_capacity": 0.38,
        "wilting_point": 0.20,
        "infiltration_rate": 10,
        "irrigation_efficiency": 0.75,
        "drainage": "slow",
    },
}


# ==================== 参考蒸散发计算 ====================

def calculate_eto_simple(
    temp_high: float,
    temp_low: float,
    humidity: float
) -> float:
    """
    简化的参考蒸散发（ET0）计算方法。
    基于 Hargreaves 公式的简化版本，适合无风速数据时使用。

    参数:
        temp_high: 最高温度 (°C)
        temp_low: 最低温度 (°C)
        humidity: 相对湿度 (%)

    返回:
        参考蒸散发 ET0 (mm/day)
    """
    # 平均温度
    t_mean = (temp_high + temp_low) / 2

    # 温度范围
    t_range = temp_high - temp_low

    # 基础蒸散发估算（温度驱动）
    # 使用修正的 Hargreaves 公式
    et0_base = 0.0023 * (t_mean + 17.8) * (t_range ** 0.5) * 0.408

    # 湿度调整系数
    # 高湿度降低蒸散发，低湿度增加蒸散发
    if humidity > 80:
        humidity_factor = 0.8
    elif humidity > 60:
        humidity_factor = 1.0
    elif humidity > 40:
        humidity_factor = 1.15
    else:
        humidity_factor = 1.30

    # 高温修正
    if t_mean > 30:
        temp_factor = 1.1 + (t_mean - 30) * 0.03
    elif t_mean < 10:
        temp_factor = 0.7
    else:
        temp_factor = 1.0

    et0 = et0_base * humidity_factor * temp_factor

    # 限制在合理范围内
    return max(1.0, min(et0, 12.0))


def get_crop_coefficient(crop: str, stage: str) -> float:
    """
    获取作物系数 Kc。

    参数:
        crop: 作物名称
        stage: 生长阶段（中文或英文）

    返回:
        作物系数 Kc 值
    """
    if crop not in CROP_COEFFICIENTS:
        return 0.75  # 默认值

    kc_table = CROP_COEFFICIENTS[crop]

    # 尝试直接匹配英文阶段
    if stage in kc_table:
        return kc_table[stage]

    # 尝试中文映射
    stage_key = STAGE_MAPPING.get(stage, "default")
    return kc_table.get(stage_key, kc_table["default"])


# ==================== 灌溉需求计算 ====================

def calculate_irrigation_need(
    crop_type: str,
    growth_stage: str,
    soil_type: str,
    recent_rainfall_mm: float,
    temperature_high: float,
    temperature_low: float,
    humidity: float
) -> Dict:
    """
    计算灌溉需求的主函数。

    参数:
        crop_type: 作物类型
        growth_stage: 生长阶段
        soil_type: 土壤类型 (sandy/loam/clay)
        recent_rainfall_mm: 近期降雨量 (mm)
        temperature_high: 最高温度 (°C)
        temperature_low: 最低温度 (°C)
        humidity: 相对湿度 (%)

    返回:
        包含灌溉计划的字典
    """
    # 获取土壤特性
    soil = SOIL_PROPERTIES.get(soil_type, SOIL_PROPERTIES["loam"])

    # 计算参考蒸散发
    et0 = calculate_eto_simple(temperature_high, temperature_low, humidity)

    # 获取作物系数
    kc = get_crop_coefficient(crop_type, growth_stage)

    # 计算作物需水量 (ETc = Kc × ET0)
    etc = kc * et0

    # 计算有效降雨量（降雨的 70-80% 可被作物利用）
    effective_rainfall = recent_rainfall_mm * 0.75

    # 计算净灌溉需求
    net_irrigation = max(0, etc - effective_rainfall)

    # 考虑土壤保水能力调整
    # 沙质土需要更频繁少量灌溉，黏土可以少量大灌
    if soil_type == "sandy":
        # 沙质土：少量多次
        irrigation_amount = net_irrigation * 1.2  # 增加20%补偿深层渗漏
        frequency_days = 2
    elif soil_type == "clay":
        # 黏土：可以一次灌够
        irrigation_amount = net_irrigation * 0.9  # 减少10%，黏土保水好
        frequency_days = 5
    else:
        # 壤土：适中
        irrigation_amount = net_irrigation * 1.0
        frequency_days = 3

    # 考虑灌溉效率
    gross_irrigation = irrigation_amount / soil["irrigation_efficiency"]

    # 计算灌溉时长（假设灌溉强度 10 mm/h）
    irrigation_intensity = 10  # mm/h
    irrigation_hours = gross_irrigation / irrigation_intensity

    # 判断是否需要灌溉
    irrigation_needed = net_irrigation > 2.0  # 需求超过2mm才值得灌溉

    # 计算下次灌溉日期
    if irrigation_needed:
        if soil_type == "sandy":
            next_days = 1  # 沙质土需要尽快灌溉
        elif soil_type == "clay":
            next_days = 3 if humidity < 60 else 5
        else:
            next_days = 2
    else:
        next_days = frequency_days

    next_irrigation = datetime.now() + timedelta(days=next_days)

    # 节水建议
    water_saving_tips = get_water_saving_tips(
        crop_type, growth_stage, soil_type, humidity, temperature_high
    )

    # 构建结果
    result = {
        "crop_type": crop_type,
        "growth_stage": growth_stage,
        "soil_type": soil["name"],
        "weather": {
            "temperature_high": f"{temperature_high}°C",
            "temperature_low": f"{temperature_low}°C",
            "humidity": f"{humidity}%",
            "recent_rainfall": f"{recent_rainfall_mm}mm",
        },
        "calculation": {
            "reference_eto": round(et0, 2),
            "crop_coefficient_kc": round(kc, 2),
            "crop_water_need_etc": round(etc, 2),
            "effective_rainfall": round(effective_rainfall, 2),
            "net_irrigation_need": round(net_irrigation, 2),
        },
        "irrigation_plan": {
            "irrigation_needed": irrigation_needed,
            "irrigation_needed_mm": round(gross_irrigation, 1),
            "irrigation_duration_hours": round(irrigation_hours, 1),
            "irrigation_frequency_days": frequency_days,
            "next_irrigation_date": next_irrigation.strftime("%Y-%m-%d"),
            "irrigation_method": get_recommended_method(crop_type, soil_type),
        },
        "water_saving_tips": water_saving_tips,
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }

    return result


def get_recommended_method(crop: str, soil: str) -> str:
    """推荐灌溉方式"""
    if crop in ["水稻"]:
        return "浅湿交替灌溉"
    elif soil == "sandy":
        return "滴灌或喷灌（少量多次）"
    elif soil == "clay":
        return "沟灌或畦灌"
    else:
        return "根据作物选择滴灌或沟灌"


def get_water_saving_tips(
    crop: str, stage: str, soil: str, humidity: float, temp: float
) -> List[str]:
    """生成节水灌溉建议"""
    tips = []

    # 基于土壤类型的建议
    if soil == "sandy":
        tips.append("沙质土保水性差，建议采用滴灌方式，少量多次灌溉")
    elif soil == "clay":
        tips.append("黏土入渗慢，灌溉时注意控制流量，避免积水")

    # 基于天气的建议
    if humidity > 75:
        tips.append("空气湿度大，蒸发量低，可适当减少灌溉量")
    if temp > 35:
        tips.append("高温天气，建议在清晨或傍晚灌溉，减少蒸发损失")

    # 基于作物的建议
    if crop == "水稻":
        tips.append("水稻采用浅湿交替灌溉技术，可节水20-30%")
    elif crop in ["番茄", "黄瓜", "辣椒"]:
        tips.append("果菜类采用膜下滴灌，既节水又降低棚内湿度")

    # 基于生长期的建议
    stage_key = STAGE_MAPPING.get(stage, "")
    if stage_key == "initial":
        tips.append("苗期需水量小，保持土壤适度湿润即可")
    elif stage_key == "mid_season":
        tips.append("生长旺盛期需水量大，保证充足供水")
    elif stage_key == "late_season":
        tips.append("成熟期适当控水，有利于提高品质")

    tips.append("建议安装土壤湿度监测设备，实现精准灌溉")

    return tips


# ==================== 命令行入口 ====================

def main():
    """命令行入口函数"""
    parser = argparse.ArgumentParser(
        description="农业灌溉调度计算工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python irrigation_scheduler.py --crop 番茄 --stage 开花期 --soil loam \\
      --rainfall 5 --temp-high 32 --temp-low 22 --humidity 60
  python irrigation_scheduler.py --crop 水稻 --stage 分蘖期 --soil clay --json
        """
    )

    parser.add_argument("--crop", type=str, required=True, help="作物类型")
    parser.add_argument("--stage", type=str, required=True, help="生长阶段")
    parser.add_argument(
        "--soil", type=str, choices=["sandy", "loam", "clay"],
        default="loam", help="土壤类型：sandy（沙土）、loam（壤土）、clay（黏土）"
    )
    parser.add_argument("--rainfall", type=float, default=0, help="近期降雨量 (mm)")
    parser.add_argument("--temp-high", type=float, required=True, help="最高温度 (°C)")
    parser.add_argument("--temp-low", type=float, required=True, help="最低温度 (°C)")
    parser.add_argument("--humidity", type=float, default=60, help="相对湿度 (%)")
    parser.add_argument("--json", action="store_true", help="输出JSON格式")

    args = parser.parse_args()

    # 执行计算
    result = calculate_irrigation_need(
        crop_type=args.crop,
        growth_stage=args.stage,
        soil_type=args.soil,
        recent_rainfall_mm=args.rainfall,
        temperature_high=args.temp_high,
        temperature_low=args.temp_low,
        humidity=args.humidity,
    )

    # 输出结果
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        # 人类友好的输出
        plan = result["irrigation_plan"]
        calc = result["calculation"]

        print(f"\n{'='*60}")
        print(f"  灌溉调度报告 - {result['crop_type']}")
        print(f"{'='*60}")
        print(f"  生长阶段: {result['growth_stage']}")
        print(f"  土壤类型: {result['soil_type']}")
        print(f"\n  【天气条件】")
        print(f"  温度: {result['weather']['temperature_low']} ~ {result['weather']['temperature_high']}")
        print(f"  湿度: {result['weather']['humidity']}")
        print(f"  近期降雨: {result['weather']['recent_rainfall']}")

        print(f"\n  【需水计算】")
        print(f"  参考蒸散发 (ET0): {calc['reference_eto']} mm/day")
        print(f"  作物系数 (Kc): {calc['crop_coefficient_kc']}")
        print(f"  作物需水量 (ETc): {calc['crop_water_need_etc']} mm/day")
        print(f"  有效降雨: {calc['effective_rainfall']} mm")

        print(f"\n  【灌溉建议】")
        if plan["irrigation_needed"]:
            print(f"  需要灌溉: 是")
            print(f"  灌溉量: {plan['irrigation_needed_mm']} mm")
            print(f"  灌溉时长: 约 {plan['irrigation_duration_hours']} 小时")
            print(f"  建议灌溉方式: {plan['irrigation_method']}")
            print(f"  下次灌溉: {plan['next_irrigation_date']}")
        else:
            print(f"  需要灌溉: 否（近期降雨充足）")
            print(f"  下次检查: {plan['next_irrigation_date']}")

        print(f"\n  【节水建议】")
        for i, tip in enumerate(result["water_saving_tips"], 1):
            print(f"  {i}. {tip}")

        print(f"\n  生成时间: {result['generated_at']}")
        print(f"{'='*60}\n")


if __name__ == "__main__":
    main()
