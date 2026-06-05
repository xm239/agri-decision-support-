#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
农业气象预警脚本

模拟气象数据，检测农业气象灾害风险，提供预警信息和防护建议。
支持的灾害类型：霜冻、干旱、暴雨、高温、大风。

用法:
    python weather_alert.py --province 山东 --city 济南 --crop 小麦
    python weather_alert.py --province 广东 --city 广州 --demo
    python weather_alert.py --province 黑龙江 --city 哈尔滨 --json
"""

import argparse
import json
import random
import sys
from datetime import datetime, timedelta
from typing import Dict, List


# ==================== 农业气象灾害阈值 ====================

# 参考中国气象局农业气象灾害标准
DISASTER_THRESHOLDS = {
    "frost": {
        "name": "霜冻",
        "temp_threshold": 0,        # 最低温度阈值 (°C)
        "severe_temp": -3,          # 重度霜冻阈值
        "description": "气温降至0°C以下，对农作物造成冻害",
    },
    "drought": {
        "name": "干旱",
        "consecutive_dry_days": 7,   # 连续无有效降雨天数
        "severe_days": 15,           # 重度干旱天数
        "rainfall_threshold": 5,     # 有效降雨阈值 (mm)
        "description": "长期无有效降雨，土壤水分不足",
    },
    "heavy_rain": {
        "name": "暴雨",
        "daily_threshold": 50,       # 日降雨量阈值 (mm)
        "severe_threshold": 100,     # 大暴雨阈值
        "description": "短时间强降雨，可能造成农田积水和洪涝",
    },
    "high_temp": {
        "name": "高温",
        "temp_threshold": 35,        # 最高温度阈值 (°C)
        "severe_temp": 38,           # 极端高温阈值
        "consecutive_days": 3,       # 连续高温天数
        "description": "持续高温天气，影响作物生长和结实",
    },
    "strong_wind": {
        "name": "大风",
        "wind_level": 8,             # 风力等级阈值
        "severe_level": 10,          # 强风等级
        "description": "大风天气，可能造成作物倒伏和设施损坏",
    },
}

# 作物对各灾害的敏感度（1-5，5为最敏感）
CROP_SENSITIVITY = {
    "水稻": {"frost": 5, "drought": 4, "heavy_rain": 3, "high_temp": 3, "strong_wind": 4},
    "小麦": {"frost": 4, "drought": 4, "heavy_rain": 3, "high_temp": 3, "strong_wind": 5},
    "玉米": {"frost": 5, "drought": 4, "heavy_rain": 3, "high_temp": 3, "strong_wind": 5},
    "棉花": {"frost": 5, "drought": 3, "heavy_rain": 4, "high_temp": 2, "strong_wind": 4},
    "蔬菜": {"frost": 5, "drought": 4, "heavy_rain": 4, "high_temp": 4, "strong_wind": 3},
    "果树": {"frost": 5, "drought": 3, "heavy_rain": 2, "high_temp": 2, "strong_wind": 5},
}


# ==================== 模拟气象数据 ====================

def generate_weather_data(province: str, city: str, demo: bool = False) -> Dict:
    """
    生成模拟气象数据。
    在实际应用中，这里应该调用真实的气象API。

    参数:
        province: 省份
        city: 城市
        demo: 是否使用演示数据（固定数据）

    返回:
        包含7天天气预报的字典
    """
    # 基础温度范围（根据纬度大致估算）
    base_temps = {
        "黑龙江": (-5, 5), "吉林": (-3, 7), "辽宁": (0, 10),
        "北京": (5, 18), "天津": (5, 18), "河北": (5, 18),
        "山东": (8, 20), "河南": (10, 22), "山西": (5, 18),
        "湖北": (12, 25), "湖南": (15, 28), "江西": (15, 28),
        "安徽": (12, 25), "江苏": (12, 25), "浙江": (15, 28),
        "广东": (20, 32), "广西": (20, 32), "福建": (18, 30),
        "海南": (22, 35), "台湾": (20, 32),
        "四川": (12, 25), "贵州": (12, 22), "云南": (10, 25),
        "重庆": (15, 28),
        "陕西": (8, 20), "甘肃": (5, 18), "宁夏": (5, 18),
        "新疆": (5, 20), "内蒙古": (0, 15),
        "西藏": (-5, 15), "青海": (0, 15),
    }

    # 获取基础温度范围
    temp_range = base_temps.get(province, (10, 25))

    if demo:
        # 演示模式：包含各种灾害的样本数据
        return generate_demo_data(province, city, temp_range)

    # 正常模式：生成随机但合理的天气数据
    forecast = []
    today = datetime.now()

    for i in range(7):
        date = today + timedelta(days=i)
        # 生成合理温度
        temp_low = temp_range[0] + random.uniform(-3, 5)
        temp_high = temp_range[1] + random.uniform(-5, 5)

        # 生成降水概率
        rain_chance = random.random()
        rainfall = 0
        if rain_chance > 0.6:
            rainfall = random.uniform(0, 40)
        elif rain_chance > 0.8:
            rainfall = random.uniform(30, 80)

        # 生成风速
        wind_speed = random.uniform(2, 25)  # km/h
        wind_level = int(wind_speed / 3)  # 粗略转换为风力等级

        day_data = {
            "date": date.strftime("%Y-%m-%d"),
            "temp_high": round(temp_high, 1),
            "temp_low": round(temp_low, 1),
            "humidity": random.randint(40, 90),
            "rainfall_mm": round(rainfall, 1),
            "wind_level": wind_level,
            "weather": get_weather_desc(temp_high, temp_low, rainfall, wind_level),
        }
        forecast.append(day_data)

    return {
        "province": province,
        "city": city,
        "forecast": forecast,
        "data_source": "模拟数据（仅供参考）",
    }


def generate_demo_data(province: str, city: str, temp_range: tuple) -> Dict:
    """生成包含各种灾害场景的演示数据"""
    today = datetime.now()
    forecast = [
        # 正常天气
        {
            "date": today.strftime("%Y-%m-%d"),
            "temp_high": 22, "temp_low": 12, "humidity": 55,
            "rainfall_mm": 0, "wind_level": 3, "weather": "晴",
        },
        # 高温预警
        {
            "date": (today + timedelta(days=1)).strftime("%Y-%m-%d"),
            "temp_high": 36, "temp_low": 26, "humidity": 45,
            "rainfall_mm": 0, "wind_level": 2, "weather": "晴热",
        },
        # 继续高温
        {
            "date": (today + timedelta(days=2)).strftime("%Y-%m-%d"),
            "temp_high": 38, "temp_low": 28, "humidity": 40,
            "rainfall_mm": 0, "wind_level": 2, "weather": "酷热",
        },
        # 暴雨
        {
            "date": (today + timedelta(days=3)).strftime("%Y-%m-%d"),
            "temp_high": 28, "temp_low": 22, "humidity": 95,
            "rainfall_mm": 75, "wind_level": 4, "weather": "暴雨",
        },
        # 大风
        {
            "date": (today + timedelta(days=4)).strftime("%Y-%m-%d"),
            "temp_high": 25, "temp_low": 15, "humidity": 60,
            "rainfall_mm": 5, "wind_level": 8, "weather": "大风",
        },
        # 霜冻（模拟寒冷地区）
        {
            "date": (today + timedelta(days=5)).strftime("%Y-%m-%d"),
            "temp_high": 5, "temp_low": -2, "humidity": 45,
            "rainfall_mm": 0, "wind_level": 3, "weather": "霜冻",
        },
        # 恢复正常
        {
            "date": (today + timedelta(days=6)).strftime("%Y-%m-%d"),
            "temp_high": 20, "temp_low": 10, "humidity": 55,
            "rainfall_mm": 0, "wind_level": 2, "weather": "晴",
        },
    ]

    return {
        "province": province,
        "city": city,
        "forecast": forecast,
        "data_source": "演示数据（包含多种灾害场景）",
    }


def get_weather_desc(temp_high: float, temp_low: float, rainfall: float, wind: int) -> str:
    """根据气象要素生成天气描述"""
    if rainfall > 50:
        return "暴雨"
    elif rainfall > 25:
        return "大雨"
    elif rainfall > 10:
        return "中雨"
    elif rainfall > 0:
        return "小雨"
    elif temp_high > 35:
        return "酷热"
    elif temp_low < 0:
        return "霜冻"
    elif wind >= 8:
        return "大风"
    else:
        return "晴"


# ==================== 灾害检测 ====================

def check_disasters(weather_data: Dict, crop_type: str = None) -> List[Dict]:
    """
    检测天气数据中的农业灾害风险。

    参数:
        weather_data: 天气预报数据
        crop_type: 作物类型（可选，用于评估影响程度）

    返回:
        预警列表
    """
    alerts = []
    forecast = weather_data["forecast"]

    # 检测霜冻
    frost_days = [d for d in forecast if d["temp_low"] < DISASTER_THRESHOLDS["frost"]["temp_threshold"]]
    if frost_days:
        min_temp = min(d["temp_low"] for d in frost_days)
        severity = "重度" if min_temp < DISASTER_THRESHOLDS["frost"]["severe_temp"] else "轻度"

        # 计算作物影响
        impact = ""
        if crop_type and crop_type in CROP_SENSITIVITY:
            sensitivity = CROP_SENSITIVITY[crop_type]["frost"]
            if sensitivity >= 4:
                impact = f"，{crop_type}对霜冻高度敏感，需重点防护"

        alerts.append({
            "type": "霜冻",
            "severity": severity,
            "time": f"{frost_days[0]['date']} 至 {frost_days[-1]['date']}",
            "description": f"预计最低温度 {min_temp}°C，可能出现{severity}霜冻{impact}",
            "affected_days": len(frost_days),
            "protection_measures": [
                "提前灌溉，利用水的比热容保护作物",
                "覆盖地膜或草帘保温",
                "果园可采用熏烟法防霜",
                "温室大棚检查保温设施",
                "霜冻后及时喷施叶面肥恢复长势",
            ],
        })

    # 检测干旱
    dry_days = [d for d in forecast if d["rainfall_mm"] < DISASTER_THRESHOLDS["drought"]["rainfall_threshold"]]
    if len(dry_days) >= 5:  # 预报期内大部分无雨
        severity = "重度" if len(dry_days) >= 6 else "轻度"

        impact = ""
        if crop_type and crop_type in CROP_SENSITIVITY:
            sensitivity = CROP_SENSITIVITY[crop_type]["drought"]
            if sensitivity >= 4:
                impact = f"，{crop_type}需水量大，注意及时灌溉"

        alerts.append({
            "type": "干旱",
            "severity": severity,
            "time": f"{forecast[0]['date']} 至 {forecast[-1]['date']}",
            "description": f"预计未来一周无有效降雨，可能出现{severity}旱情{impact}",
            "affected_days": len(dry_days),
            "protection_measures": [
                "合理安排灌溉计划，优先保证关键期用水",
                "采用滴灌、喷灌等节水灌溉技术",
                "覆盖地膜或秸秆减少土壤水分蒸发",
                "中耕松土保墒",
                "适当追施抗旱剂",
            ],
        })

    # 检测暴雨
    heavy_rain_days = [d for d in forecast if d["rainfall_mm"] >= DISASTER_THRESHOLDS["heavy_rain"]["daily_threshold"]]
    if heavy_rain_days:
        max_rainfall = max(d["rainfall_mm"] for d in heavy_rain_days)
        severity = "重度" if max_rainfall >= DISASTER_THRESHOLDS["heavy_rain"]["severe_threshold"] else "轻度"

        alerts.append({
            "type": "暴雨",
            "severity": severity,
            "time": f"{heavy_rain_days[0]['date']} 至 {heavy_rain_days[-1]['date']}",
            "description": f"预计日最大降雨量 {max_rainfall}mm，可能出现{severity}暴雨",
            "affected_days": len(heavy_rain_days),
            "protection_measures": [
                "提前清理田间沟渠，确保排水通畅",
                "低洼地块提前做好排涝准备",
                "加固大棚等农业设施",
                "雨后及时排水，防止作物受淹",
                "注意防治雨后病虫害",
            ],
        })

    # 检测高温
    high_temp_days = [d for d in forecast if d["temp_high"] >= DISASTER_THRESHOLDS["high_temp"]["temp_threshold"]]
    if high_temp_days:
        max_temp = max(d["temp_high"] for d in high_temp_days)
        severity = "重度" if max_temp >= DISASTER_THRESHOLDS["high_temp"]["severe_temp"] else "轻度"

        impact = ""
        if crop_type and crop_type in CROP_SENSITIVITY:
            sensitivity = CROP_SENSITIVITY[crop_type]["high_temp"]
            if sensitivity >= 4:
                impact = f"，{crop_type}高温敏感，注意防暑降温"

        alerts.append({
            "type": "高温",
            "severity": severity,
            "time": f"{high_temp_days[0]['date']} 至 {high_temp_days[-1]['date']}",
            "description": f"预计最高温度 {max_temp}°C，可能出现{severity}高温热害{impact}",
            "affected_days": len(high_temp_days),
            "protection_measures": [
                "加强灌溉，保持土壤湿润",
                "覆盖遮阳网降低田间温度",
                "温室大棚开启通风降温",
                "喷施磷酸二氢钾增强作物抗热性",
                "高温时段避免田间作业",
            ],
        })

    # 检测大风
    strong_wind_days = [d for d in forecast if d["wind_level"] >= DISASTER_THRESHOLDS["strong_wind"]["wind_level"]]
    if strong_wind_days:
        max_wind = max(d["wind_level"] for d in strong_wind_days)
        severity = "重度" if max_wind >= DISASTER_THRESHOLDS["strong_wind"]["severe_level"] else "轻度"

        alerts.append({
            "type": "大风",
            "severity": severity,
            "time": f"{strong_wind_days[0]['date']} 至 {strong_wind_days[-1]['date']}",
            "description": f"预计最大风力 {max_wind} 级，可能出现{severity}大风",
            "affected_days": len(strong_wind_days),
            "protection_measures": [
                "加固大棚骨架和覆盖物",
                "高秆作物提前培土防倒伏",
                "果树加固支撑，必要时采摘成熟果实",
                "暂停喷药作业，避免农药飘移",
                "大风过后检查受损情况，及时补救",
            ],
        })

    return alerts


# ==================== 综合建议 ====================

def get_general_advice(alerts: List[Dict], crop_type: str = None) -> List[str]:
    """根据预警情况生成综合建议"""
    advice = []

    if not alerts:
        advice.append("未来一周天气条件总体适宜农事活动")
        advice.append("建议抓住有利天气，做好常规田间管理")
        if crop_type:
            advice.append(f"{crop_type}当前生长正常，继续保持常规管理措施")
    else:
        # 有预警时的综合建议
        alert_types = [a["type"] for a in alerts]

        if "暴雨" in alert_types or "大风" in alert_types:
            advice.append("恶劣天气来临前，做好设施加固和排水准备")

        if "高温" in alert_types and "干旱" in alert_types:
            advice.append("高温干旱叠加，需加强灌溉和遮阳措施")

        if "霜冻" in alert_types:
            advice.append("霜冻天气注意保温防冻，关注天气变化及时采取措施")

        advice.append("密切关注天气预报，及时调整农事安排")
        advice.append("做好灾害应急物资准备")

    return advice


# ==================== 命令行入口 ====================

def main():
    """命令行入口函数"""
    parser = argparse.ArgumentParser(
        description="农业气象预警工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python weather_alert.py --province 山东 --city 济南 --crop 小麦
  python weather_alert.py --province 广东 --city 广州 --demo
  python weather_alert.py --province 黑龙江 --city 哈尔滨 --json
        """
    )

    parser.add_argument("--province", type=str, required=True, help="省份名称")
    parser.add_argument("--city", type=str, required=True, help="城市名称")
    parser.add_argument("--crop", type=str, help="作物类型（可选）")
    parser.add_argument("--demo", action="store_true", help="使用演示数据")
    parser.add_argument("--json", action="store_true", help="输出JSON格式")

    args = parser.parse_args()

    # 生成天气数据
    weather_data = generate_weather_data(args.province, args.city, demo=args.demo)

    # 检测灾害
    alerts = check_disasters(weather_data, args.crop)

    # 生成综合建议
    general_advice = get_general_advice(alerts, args.crop)

    # 构建结果
    result = {
        "location": {
            "province": args.province,
            "city": args.city,
        },
        "crop_type": args.crop,
        "weather_forecast": weather_data["forecast"],
        "alerts": alerts,
        "alerts_count": len(alerts),
        "general_advice": general_advice,
        "data_source": weather_data["data_source"],
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }

    # 输出结果
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        # 人类友好的输出
        print(f"\n{'='*60}")
        print(f"  农业气象预警报告 - {args.province} {args.city}")
        if args.crop:
            print(f"  关注作物: {args.crop}")
        print(f"{'='*60}")

        # 天气概况
        print(f"\n  【未来7天天气预报】")
        print(f"  {'日期':<12} {'天气':<8} {'温度':<15} {'降雨':<10} {'风力'}")
        print(f"  {'-'*55}")
        for day in weather_data["forecast"]:
            temp = f"{day['temp_low']}-{day['temp_high']}°C"
            rain = f"{day['rainfall_mm']}mm"
            wind = f"{day['wind_level']}级"
            print(f"  {day['date']:<12} {day['weather']:<8} {temp:<15} {rain:<10} {wind}")

        # 预警信息
        print(f"\n  【预警信息】")
        if alerts:
            print(f"  共 {len(alerts)} 条预警：\n")
            for i, alert in enumerate(alerts, 1):
                print(f"  {i}. 【{alert['severity']}{alert['type']}预警】")
                print(f"     时间: {alert['time']}")
                print(f"     描述: {alert['description']}")
                print(f"     防护措施:")
                for measure in alert["protection_measures"]:
                    print(f"       - {measure}")
                print()
        else:
            print(f"  暂无农业气象灾害预警")

        # 综合建议
        print(f"  【综合建议】")
        for i, advice in enumerate(general_advice, 1):
            print(f"  {i}. {advice}")

        print(f"\n  数据来源: {weather_data['data_source']}")
        print(f"  生成时间: {result['generated_at']}")
        print(f"{'='*60}\n")


if __name__ == "__main__":
    main()
