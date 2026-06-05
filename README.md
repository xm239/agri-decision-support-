# 农业决策支持系统 - Claude Code Skills

基于 Claude Code Skills 的农业智能决策支持工具集，帮助农户和农业工作者做出科学的种植决策。

## 功能简介

本项目包含三个核心技能（Skills）：

### 1. 种植日历 (planting-calendar)

根据地区和作物类型，智能计算最佳播种、移栽、收获时间，生成完整的农事日程安排。

- 支持 15+ 种主要农作物（水稻、小麦、玉米、大豆、棉花、油菜等）
- 覆盖不同气候区域的时间调整
- 提供关键生长期提醒和风险预警

### 2. 灌溉调度 (irrigation-schedule)

基于 FAO 彭曼-蒙特斯方法，科学计算作物需水量，制定灌溉计划。

- 根据土壤类型、天气条件自动计算灌溉需求
- 支持不同作物和生长期的需水系数（Kc）
- 提供节水灌溉建议

### 3. 农业气象预警 (agri-weather-alert)

监测农业气象灾害风险，及时发出预警并提供防护建议。

- 覆盖霜冻、干旱、暴雨、高温、大风等主要农业灾害
- 根据作物类型提供针对性防护措施
- 支持模拟数据演示

## 安装

### 前置要求

- Python 3.8+
- Claude Code CLI

### 安装步骤

1. 克隆仓库：

```bash
git clone <repository-url>
cd agri-decision-support
```

2. 安装依赖：

```bash
pip install -r requirements.txt
```

3. 在 Claude Code 中使用：

Skills 会自动加载到 Claude Code 中，直接在对话中描述您的需求即可触发相应技能。

## 使用方法

### 种植日历

在 Claude Code 中直接询问：

- "我想在北京种小麦，什么时候播种？"
- "帮我安排一下今年的种植计划，我在河南，想种玉米和大豆"
- "水稻的种植时间表是什么？"

### 灌溉调度

- "今天需要浇水吗？我种的是番茄，现在是开花期"
- "帮我计算一下灌溉量，土壤是沙质的，最近一周没下雨"

### 农业气象预警

- "最近有什么天气预警吗？我在山东种小麦"
- "未来一周有没有霜冻风险？"

## 目录结构

```
agri-decision-support/
├── .claude/
│   └── skills/
│       ├── planting-calendar/
│       │   └── SKILL.md          # 种植日历技能定义
│       ├── irrigation-schedule/
│       │   └── SKILL.md          # 灌溉调度技能定义
│       └── agri-weather-alert/
│           └── SKILL.md          # 气象预警技能定义
├── scripts/
│   ├── planting_calendar.py      # 种植日历计算脚本
│   ├── irrigation_scheduler.py   # 灌溉调度计算脚本
│   └── weather_alert.py          # 气象预警脚本
├── requirements.txt
├── .gitignore
└── README.md
```

## 数据来源

- 种植日历数据基于中国农业科学院推荐的农事安排
- 灌溉计算参考 FAO 彭曼-蒙特斯方法
- 气象灾害阈值参考中国气象局农业气象标准

## 贡献

欢迎提交 Issue 和 Pull Request 来改进本项目。

## 许可证

MIT License
