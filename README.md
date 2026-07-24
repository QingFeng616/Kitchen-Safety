# 智能厨房安全监测固件（ESP32）

基于 ESP32 + MicroPython 的厨房安全联动系统：边缘端自适应决策（Q-Learning）+ 端云协同。覆盖燃气 / 烟雾 / 温湿度 / 人体 / 水浸多类传感，微秒级查表决策，并具备不依赖模型的硬阈值旁路兜底。

## 特性

- **分层架构 + 硬件抽象层（HAL）**：同一套业务代码，ESP32 上跑真实驱动，PC 上跑随机模拟，无需开发板即可验证与单元测试。
- **边缘决策引擎**：Q-Learning 五维状态离散化（108 组合），四级动作对外归并为安全 / 预警 / 报警三级；Q 表持久化（`q_table.json`）支持在线持续学习。
- **双保险安全**：RL 决策之外引入硬阈值旁路，传感器突破物理硬限时强制紧急切断；Q 表冷启动注入安全先验，未训练时也能即时关阀。
- **端云通信**：MQTT + WiFi 对接巴法云，JSON 上报 + 心跳 + 指数退避重连，支持远程控阀 / 控排风。

## 目录结构

```
code/
├── config.py        # 集中配置 + ESP32/PC 时间兼容层
├── hal.py           # 硬件抽象层（真实驱动 / PC 模拟 二选一）
├── sensors.py       # 传感器采集（调用 HAL）
├── actuators.py     # 执行器控制（调用 HAL）
├── rl.py            # Q-Learning 决策：编码 / 选动作 / 奖励 / 更新 / 持久化
├── comm.py          # WiFi + MQTT（巴法云）通信，含断线重连与远程控阀
├── main.py          # 状态机主循环，串联以上模块
└── test_mock.py     # PC 端无硬件测试，验证决策逻辑
```

## 快速开始

### 1. 配置凭据（重要）

真实 WiFi / 巴法云凭据**不写在 `config.py`**。请在本目录新建 `config_local.py`（该文件已被 `.gitignore` 忽略，不会上传到仓库）：

```python
# config_local.py
WIFI_SSID = "你的WiFi名"
WIFI_PASSWORD = "你的WiFi密码"
MQTT_UID = "你的巴法云UID"
```

`config.py` 中的同名变量会在运行时被 `config_local.py` 自动覆盖。未创建该文件时仅能跑 PC 模拟，无法真正联网。

### 2. 运行

- **烧录 ESP32**：将 `code/` 整体拷贝到设备，运行 `main.py`（自动启用真实 HAL）。
- **无硬件演示**：`python main.py`（走 mock 模式打印日志）；`python test_mock.py` 验证决策逻辑（危险 → 动作 3，正常 → 动作 0）。

## 说明

- `config_local.py`、`__pycache__/`、`q_table.json`、`.workbuddy/` 等均已被 `.gitignore` 排除，不会进入版本库。
- 本项目仅供学习与研究使用。
