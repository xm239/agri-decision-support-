#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
种植日历计算脚本

根据作物类型、地区和种植模式，计算最佳播种、移栽、收获时间，
生成完整的农事日程安排和风险预警。

用法:
    python planting_calendar.py --crop 水稻 --region 华南 --mode direct_seed
    python planting_calendar.py --crop 小麦 --region 华北 --mode transplant --json
"""

import argparse
import json
import sys
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple


# ==================== 气候区域定义 ====================

# 中国主要农业气候区域及其特征
CLIMATE_ZONES = {
    "东北": {"temp_offset": -15, "season_shift": -20, "frost_free_days": 140},
    "华北": {"temp_offset": -10, "season_shift": -10, "frost_free_days": 180},
    "华中": {"temp_offset": 0, "season_shift": 0, "frost_free_days": 230},
    "华南": {"temp_offset": 10, "season_shift": 15, "frost_free_days": 330},
    "西南": {"temp_offset": 5, "season_shift": 5, "frost_free_days": 260},
    "西北": {"temp_offset": -12, "season_shift": -15, "frost_free_days": 160},
    "青藏": {"temp_offset": -20, "season_shift": -30, "frost_free_days": 100},
}

# 区域别名映射，方便用户输入
REGION_ALIASES = {
    "黑龙江": "东北", "吉林": "东北", "辽宁": "东北",
    "北京": "华北", "天津": "华北", "河北": "华北", "山西": "华北", "山东": "华北", "河南": "华北",
    "湖北": "华中", "湖南": "华中", "江西": "华中", "安徽": "华中", "江苏": "华中", "浙江": "华中",
    "广东": "华南", "广西": "华南", "福建": "华南", "海南": "华南", "台湾": "华南",
    "四川": "西南", "贵州": "西南", "云南": "西南", "重庆": "西南",
    "陕西": "西北", "甘肃": "西北", "宁夏": "西北", "新疆": "西北", "内蒙古": "西北",
    "西藏": "青藏", "青海": "青藏",
}


# ==================== 作物种植数据库 ====================

# 每种作物的基础种植日历（以华中地区为基准，月份/日）
# 包含：播种期、移栽期、关键生长期、收获期、适宜温度范围
CROP_CALENDARS = {
    "水稻": {
        "direct_seed": {
            "sowing": (4, 1, 4, 20),          # 播种期：4月1日-4月20日
            "seedling": (4, 20, 5, 10),        # 苗期
            "tillering": (5, 10, 6, 20),       # 分蘖期
            "heading": (7, 10, 7, 30),         # 抽穗期
            "grain_fill": (8, 1, 9, 10),       # 灌浆期
            "harvest": (9, 15, 10, 15),        # 收获期
        },
        "transplant": {
            "sowing": (3, 15, 4, 5),           # 育秧
            "transplant": (4, 25, 5, 15),      # 移栽期
            "tillering": (5, 15, 6, 25),       # 分蘖期
            "heading": (7, 15, 8, 5),          # 抽穗期
            "grain_fill": (8, 10, 9, 15),      # 灌浆期
            "harvest": (9, 20, 10, 20),        # 收获期
        },
        "optimal_temp": (20, 35),
        "water_need": "high",
        "tips": "水稻种植需保证充足水源，分蘖期注意晒田控苗",
    },
    "小麦": {
        "direct_seed": {
            "sowing": (10, 10, 11, 5),        # 秋播
            "emergence": (11, 5, 11, 25),      # 出苗期
            "winter_dormancy": (12, 1, 2, 15), # 越冬期
            "green_up": (2, 20, 3, 15),        # 返青期
            "jointing": (3, 20, 4, 20),        # 拔节期
            "heading": (4, 25, 5, 10),         # 抽穗期
            "grain_fill": (5, 15, 6, 10),      # 灌浆期
            "harvest": (6, 1, 6, 25),          # 收获期
        },
        "transplant": None,  # 小麦一般直播
        "optimal_temp": (12, 25),
        "water_need": "medium",
        "tips": "小麦种植注意适期播种，过早易旺长，过晚苗弱",
    },
    "玉米": {
        "direct_seed": {
            "sowing": (4, 15, 5, 10),         # 春播玉米
            "emergence": (5, 1, 5, 20),        # 出苗期
            "jointing": (6, 1, 6, 30),         # 拔节期
            "tasseling": (7, 1, 7, 20),        # 抽雄期
            "grain_fill": (7, 25, 8, 30),      # 灌浆期
            "harvest": (9, 1, 10, 1),          # 收获期
        },
        "transplant": None,  # 玉米一般直播
        "optimal_temp": (20, 32),
        "water_need": "medium",
        "tips": "玉米拔节期和抽穗期是需水关键期，遇旱需及时灌溉",
    },
    "大豆": {
        "direct_seed": {
            "sowing": (4, 25, 5, 20),         # 播种期
            "emergence": (5, 10, 5, 30),       # 出苗期
            "branching": (6, 1, 6, 25),        # 分枝期
            "flowering": (7, 1, 7, 25),        # 开花期
            "pod_fill": (8, 1, 8, 30),         # 结荚鼓粒期
            "harvest": (9, 15, 10, 10),        # 收获期
        },
        "transplant": None,
        "optimal_temp": (20, 30),
        "water_need": "medium",
        "tips": "大豆开花结荚期是需水关键期，土壤湿度保持60-70%",
    },
    "棉花": {
        "direct_seed": {
            "sowing": (4, 10, 4, 30),         # 播种期
            "emergence": (4, 25, 5, 15),       # 出苗期
            "squaring": (6, 1, 6, 25),         # 现蕾期
            "flowering": (7, 1, 8, 15),        # 开花期
            "boll_open": (8, 25, 10, 15),      # 吐絮期
            "harvest": (9, 1, 11, 15),         # 采收期（多次采收）
        },
        "transplant": {
            "sowing": (3, 15, 3, 30),
            "transplant": (4, 20, 5, 10),
            "squaring": (6, 5, 6, 30),
            "flowering": (7, 5, 8, 20),
            "boll_open": (8, 30, 10, 20),
            "harvest": (9, 5, 11, 20),
        },
        "optimal_temp": (20, 35),
        "water_need": "medium",
        "tips": "棉花整枝打顶是关键管理措施，适时打顶促早熟",
    },
    "油菜": {
        "direct_seed": {
            "sowing": (9, 15, 10, 10),        # 秋播
            "rosette": (10, 15, 2, 20),        # 越冬期
            "bolting": (2, 25, 3, 25),         # 抽薹期
            "flowering": (3, 25, 4, 20),       # 开花期
            "pod_fill": (4, 25, 5, 20),        # 角果发育期
            "harvest": (5, 20, 6, 10),         # 收获期
        },
        "transplant": {
            "sowing": (9, 1, 9, 20),
            "transplant": (10, 1, 10, 25),
            "rosette": (11, 1, 2, 25),
            "bolting": (3, 1, 3, 30),
            "flowering": (3, 30, 4, 25),
            "pod_fill": (5, 1, 5, 25),
            "harvest": (5, 25, 6, 15),
        },
        "optimal_temp": (10, 25),
        "water_need": "medium",
        "tips": "油菜移栽注意合理密植，越冬期注意防冻",
    },
    "花生": {
        "direct_seed": {
            "sowing": (4, 20, 5, 15),         # 播种期
            "emergence": (5, 5, 5, 25),        # 出苗期
            "flowering": (6, 1, 6, 30),        # 开花期
            "pegging": (6, 20, 7, 20),         # 下针期
            "pod_fill": (7, 25, 8, 30),        # 结荚期
            "harvest": (9, 1, 9, 30),          # 收获期
        },
        "transplant": None,
        "optimal_temp": (22, 32),
        "water_need": "medium",
        "tips": "花生开花下针期保持土壤湿润，避免干旱影响结实",
    },
    "马铃薯": {
        "direct_seed": {
            "sowing": (2, 20, 3, 20),         # 春播
            "emergence": (3, 15, 4, 5),        # 出苗期
            "tuber_init": (4, 20, 5, 10),      # 块茎形成期
            "tuber_fill": (5, 15, 6, 20),      # 块茎膨大期
            "harvest": (6, 15, 7, 10),         # 收获期
        },
        "transplant": None,
        "optimal_temp": (15, 25),
        "water_need": "medium",
        "tips": "马铃薯块茎膨大期需充足水分，但忌积水导致烂薯",
    },
    "番茄": {
        "direct_seed": {
            "sowing": (2, 1, 2, 20),          # 育苗
            "transplant": (3, 15, 4, 5),       # 移栽（需育苗）
            "flowering": (4, 25, 5, 20),       # 开花期
            "fruit_set": (5, 15, 6, 15),       # 坐果期
            "harvest": (6, 1, 8, 30),          # 采收期
        },
        "transplant": {
            "sowing": (1, 15, 2, 10),
            "transplant": (3, 1, 3, 25),
            "flowering": (4, 15, 5, 10),
            "fruit_set": (5, 5, 6, 5),
            "harvest": (5, 25, 8, 20),
        },
        "optimal_temp": (20, 30),
        "water_need": "high",
        "tips": "番茄需搭架栽培，及时打杈整枝，注意防治早疫病",
    },
    "黄瓜": {
        "direct_seed": {
            "sowing": (3, 15, 4, 10),         # 播种期
            "seedling": (4, 1, 4, 25),         # 苗期
            "flowering": (5, 1, 5, 25),        # 开花期
            "harvest": (5, 20, 8, 30),         # 采收期
        },
        "transplant": {
            "sowing": (3, 1, 3, 20),
            "transplant": (4, 5, 4, 25),
            "flowering": (5, 5, 5, 30),
            "harvest": (5, 25, 9, 5),
        },
        "optimal_temp": (20, 32),
        "water_need": "high",
        "tips": "黄瓜需搭架引蔓，及时采收嫩瓜促进连续结瓜",
    },
    "辣椒": {
        "direct_seed": {
            "sowing": (1, 20, 2, 15),         # 育苗
            "transplant": (4, 1, 4, 25),       # 移栽
            "flowering": (5, 15, 6, 15),       # 开花期
            "harvest": (6, 20, 10, 30),        # 采收期
        },
        "transplant": {
            "sowing": (1, 10, 2, 5),
            "transplant": (3, 20, 4, 15),
            "flowering": (5, 5, 6, 5),
            "harvest": (6, 10, 10, 20),
        },
        "optimal_temp": (22, 30),
        "water_need": "medium",
        "tips": "辣椒苗期注意控水蹲苗，结果期保持水分均匀",
    },
    "白菜": {
        "direct_seed": {
            "sowing": (8, 5, 8, 25),          # 秋播
            "rosette": (9, 1, 9, 30),          # 莲座期
            "heading": (10, 1, 10, 30),        # 包心期
            "harvest": (11, 1, 11, 30),        # 收获期
        },
        "transplant": {
            "sowing": (7, 25, 8, 15),
            "transplant": (8, 20, 9, 10),
            "rosette": (9, 10, 10, 5),
            "heading": (10, 10, 11, 5),
            "harvest": (11, 5, 11, 30),
        },
        "optimal_temp": (15, 25),
        "water_need": "high",
        "tips": "白菜莲座期和包心期需充足水肥，注意防治软腐病",
    },
    "萝卜": {
        "direct_seed": {
            "sowing": (7, 25, 8, 20),         # 秋播
            "seedling": (8, 10, 8, 30),        # 苗期
            "root_expand": (9, 1, 10, 10),     # 肉质根膨大期
            "harvest": (10, 15, 11, 15),       # 收获期
        },
        "transplant": None,  # 萝卜一般直播
        "optimal_temp": (15, 25),
        "water_need": "medium",
        "tips": "萝卜肉质根膨大期保持土壤湿润，避免裂根",
    },
    "苹果": {
        "direct_seed": None,  # 苹果一般嫁接苗移栽
        "transplant": {
            "dormant_prune": (12, 1, 2, 28),   # 冬季修剪
            "bud_swell": (3, 1, 3, 20),        # 萌芽期
            "flowering": (4, 5, 4, 25),        # 花期
            "fruit_set": (5, 1, 5, 30),        # 坐果期
            "fruit_expand": (6, 1, 8, 30),     # 果实膨大期
            "harvest": (9, 1, 10, 31),         # 采收期
        },
        "optimal_temp": (15, 28),
        "water_need": "medium",
        "tips": "苹果花期注意防霜冻，果实套袋提高品质",
    },
    "柑橘": {
        "direct_seed": None,  # 柑橘一般嫁接苗移栽
        "transplant": {
            "spring_growth": (3, 1, 4, 30),    # 春梢生长期
            "flowering": (4, 15, 5, 15),       # 花期
            "fruit_set": (5, 20, 6, 30),       # 坐果期
            "fruit_expand": (7, 1, 9, 30),     # 果实膨大期
            "color_change": (10, 1, 11, 15),   # 转色期
            "harvest": (11, 1, 12, 31),        # 采收期
        },
        "optimal_temp": (15, 35),
        "water_need": "medium",
        "tips": "柑橘注意冬季防冻，果实膨大期保证水分供应",
    },
}


# ==================== 辅助函数 ====================

def resolve_region(region_input: str) -> str:
    """
    解析用户输入的地区，返回标准气候区域名称。
    支持省份名称和区域名称两种输入方式。
    """
    # 先检查是否直接是区域名称
    if region_input in CLIMATE_ZONES:
        return region_input
    # 再检查省份别名
    if region_input in REGION_ALIASES:
        return REGION_ALIASES[region_input]
    # 模糊匹配
    for province, zone in REGION_ALIASES.items():
        if province in region_input or region_input in province:
            return zone
    return "华中"  # 默认返回华中地区


def adjust_date_by_zone(base_month: int, base_day: int, zone: str, is_spring: bool = True) -> Tuple[int, int]:
    """
    根据气候区域调整日期。
    东北、西北等寒冷区域推迟春季农事，提前秋季农事。
    """
    zone_info = CLIMATE_ZONES.get(zone, CLIMATE_ZONES["华中"])
    shift = zone_info["season_shift"]

    # 转换为一年中的天数
    base_date = datetime(2024, base_month, base_day)
    if is_spring:
        adjusted = base_date + timedelta(days=shift)
    else:
        adjusted = base_date - timedelta(days=abs(shift) // 2)

    return adjusted.month, adjusted.day


def format_date_range(start_month: int, start_day: int, end_month: int, end_day: int) -> str:
    """格式化日期范围为可读字符串"""
    return f"{start_month}月{start_day}日 - {end_month}月{end_day}日"


def get_stage_actions(crop: str, stage: str) -> List[str]:
    """获取各生长阶段的农事操作建议"""
    common_actions = {
        "sowing": ["准备种子", "整地施基肥", "适时播种"],
        "transplant": ["炼苗", "整地", "适时移栽", "浇定根水"],
        "seedling": ["查苗补苗", "间苗定苗", "苗期追肥"],
        "emergence": ["查苗补苗", "破膜引苗"],
        "tillering": ["分蘖肥", "晒田控苗", "防治病虫害"],
        "jointing": ["重施拔节肥", "浇拔节水", "防治纹枯病"],
        "heading": ["防治穗颈瘟", "叶面追肥"],
        "grain_fill": ["干湿交替灌溉", "防治稻飞虱"],
        "harvest": ["适时收获", "晾晒归仓"],
        "flowering": ["辅助授粉", "防治病虫", "追施花肥"],
        "fruit_set": ["疏花疏果", "保花保果", "追肥"],
        "pod_fill": ["保持水分", "叶面喷肥"],
        "root_expand": ["均匀浇水", "追施膨大肥"],
        "heading_stage": ["包心期追肥", "束叶保护"],
        "boll_open": ["适时采收", "防治烂铃"],
        "dormant_prune": ["冬季修剪", "清园消毒"],
        "bud_swell": ["追施萌芽肥", "浇萌芽水"],
        "color_change": ["控水增糖", "铺设反光膜"],
        "spring_growth": ["抹除春梢", "追施春肥"],
    }
    return common_actions.get(stage, ["观察长势", "加强管理"])


def get_risk_warnings(crop: str, stage: str, zone: str) -> List[str]:
    """获取各阶段的风险预警"""
    warnings = []

    # 通用风险提示
    if stage in ["sowing", "transplant"]:
        warnings.append("注意天气变化，避免在倒春寒或连续阴雨天气播种/移栽")

    if stage == "flowering":
        warnings.append("花期遇连阴雨影响授粉结实，注意人工辅助授粉")

    if stage in ["harvest", "boll_open"]:
        warnings.append("收获期注意天气预报，抢晴收获，避免连阴雨造成损失")

    # 特定区域风险
    if zone in ["东北", "西北"]:
        if stage in ["sowing", "emergence"]:
            warnings.append("该区域春季气温不稳定，注意防晚霜冻害")

    if zone == "华南":
        if stage in ["flowering", "fruit_set"]:
            warnings.append("华南地区注意台风季节的防风措施")

    return warnings


# ==================== 主计算逻辑 ====================

def calculate_planting_calendar(
    crop_name: str,
    region: str,
    planting_mode: str
) -> Dict:
    """
    计算种植日历的主函数。

    参数:
        crop_name: 作物名称
        region: 地区名称
        planting_mode: 种植模式 (direct_seed/transplant)

    返回:
        包含完整种植日历信息的字典
    """
    # 验证作物是否在数据库中
    if crop_name not in CROP_CALENDARS:
        return {
            "error": f"不支持的作物类型: {crop_name}",
            "supported_crops": list(CROP_CALENDARS.keys())
        }

    crop_data = CROP_CALENDARS[crop_name]

    # 验证种植模式
    if planting_mode == "transplant" and crop_data.get("transplant") is None:
        return {
            "error": f"{crop_name}不适合移栽种植，建议使用直播模式",
            "suggested_mode": "direct_seed"
        }

    # 获取对应的日历数据
    calendar = crop_data.get(planting_mode) or crop_data.get("direct_seed")
    if not calendar:
        return {"error": f"无法获取{crop_name}的种植日历数据"}

    # 解析目标区域
    zone = resolve_region(region)

    # 构建时间线
    timeline = []
    stage_names = {
        "sowing": "播种期",
        "seedling": "苗期",
        "transplant": "移栽期",
        "emergence": "出苗期",
        "tillering": "分蘖期",
        "jointing": "拔节期",
        "heading": "抽穗期",
        "grain_fill": "灌浆期",
        "harvest": "收获期",
        "flowering": "开花期",
        "fruit_set": "坐果期",
        "pod_fill": "结荚鼓粒期",
        "root_expand": "肉质根膨大期",
        "rosette": "莲座期/越冬期",
        "heading_stage": "包心期",
        "squaring": "现蕾期",
        "boll_open": "吐絮期",
        "pegging": "下针期",
        "branching": "分枝期",
        "winter_dormancy": "越冬期",
        "green_up": "返青期",
        "tuber_init": "块茎形成期",
        "tuber_fill": "块茎膨大期",
        "dormant_prune": "冬季修剪期",
        "bud_swell": "萌芽期",
        "color_change": "转色期",
        "spring_growth": "春梢生长期",
    }

    for stage_key, (sm, sd, em, ed) in calendar.items():
        # 根据区域调整日期
        is_spring = sm < 7  # 简单判断是否为春季农事
        adj_sm, adj_sd = adjust_date_by_zone(sm, sd, zone, is_spring)
        adj_em, adj_ed = adjust_date_by_zone(em, ed, zone, is_spring)

        # 处理跨年情况（如冬小麦越冬期）
        if adj_em < adj_sm:
            adj_em += 12

        stage_info = {
            "stage": stage_names.get(stage_key, stage_key),
            "stage_key": stage_key,
            "date_range": format_date_range(adj_sm, adj_sd, adj_em, adj_ed),
            "actions": get_stage_actions(crop_name, stage_key),
            "risk_warnings": get_risk_warnings(crop_name, stage_key, zone),
        }
        timeline.append(stage_info)

    # 构建完整结果
    result = {
        "crop": crop_name,
        "region": region,
        "resolved_zone": zone,
        "planting_mode": "直播" if planting_mode == "direct_seed" else "移栽",
        "optimal_temperature": f"{crop_data['optimal_temp'][0]}-{crop_data['optimal_temp'][1]}°C",
        "water_demand": {"high": "高", "medium": "中", "low": "低"}.get(
            crop_data.get("water_need", "medium"), "中"
        ),
        "timeline": timeline,
        "tips": crop_data.get("tips", ""),
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }

    return result


# ==================== 命令行入口 ====================

def main():
    """命令行入口函数"""
    parser = argparse.ArgumentParser(
        description="农业种植日历计算工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python planting_calendar.py --crop 水稻 --region 华南 --mode direct_seed
  python planting_calendar.py --crop 小麦 --region 河北 --mode direct_seed --json
  python planting_calendar.py --list-crops
        """
    )

    parser.add_argument("--crop", type=str, help="作物名称（如：水稻、小麦、玉米）")
    parser.add_argument("--region", type=str, help="地区名称（省份或气候区域）")
    parser.add_argument(
        "--mode", type=str, choices=["direct_seed", "transplant"],
        default="direct_seed", help="种植模式：direct_seed（直播）或 transplant（移栽）"
    )
    parser.add_argument("--json", action="store_true", help="输出JSON格式")
    parser.add_argument("--list-crops", action="store_true", help="列出支持的作物")

    args = parser.parse_args()

    # 列出支持的作物
    if args.list_crops:
        print("支持的作物列表：")
        for crop in CROP_CALENDARS:
            modes = []
            if CROP_CALENDARS[crop].get("direct_seed"):
                modes.append("直播")
            if CROP_CALENDARS[crop].get("transplant"):
                modes.append("移栽")
            print(f"  - {crop}（{'/'.join(modes)}）")
        return

    # 验证必需参数
    if not args.crop or not args.region:
        parser.error("需要指定 --crop 和 --region 参数")

    # 执行计算
    result = calculate_planting_calendar(args.crop, args.region, args.mode)

    # 输出结果
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        # 人类友好的输出
        if "error" in result:
            print(f"错误: {result['error']}")
            if "supported_crops" in result:
                print(f"支持的作物: {', '.join(result['supported_crops'])}")
            sys.exit(1)

        print(f"\n{'='*60}")
        print(f"  {result['crop']}种植日历 - {result['region']}（{result['resolved_zone']}地区）")
        print(f"{'='*60}")
        print(f"  种植模式: {result['planting_mode']}")
        print(f"  适宜温度: {result['optimal_temperature']}")
        print(f"  需水量: {result['water_demand']}")
        print(f"\n  【农事时间线】")
        print(f"  {'-'*50}")

        for i, stage in enumerate(result['timeline'], 1):
            print(f"\n  {i}. {stage['stage']}")
            print(f"     时间: {stage['date_range']}")
            print(f"     操作: {', '.join(stage['actions'])}")
            if stage['risk_warnings']:
                print(f"     ⚠ 风险提示: {'; '.join(stage['risk_warnings'])}")

        print(f"\n  {'-'*50}")
        print(f"  【种植建议】")
        print(f"  {result['tips']}")
        print(f"\n  生成时间: {result['generated_at']}")
        print(f"{'='*60}\n")


if __name__ == "__main__":
    main()
