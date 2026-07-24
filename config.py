# ===================== 智能厨房安全检测系统 - 配置 =====================
# 所有引脚、阈值、网络与强化学习参数集中于此，便于移植与调参。

# ---------- 硬件引脚 ----------
PIN_MQ2    = 35   # MQ-2 燃气/烟雾 (ADC)
PIN_DHT    = 26   # DHT11 温湿度
PIN_PIR    = 27   # 人体红外
PIN_WATER  = 32   # 水浸 (上拉输入，触发时为低)
PIN_SERVO  = 13   # 燃气阀舵机 (PWM)
PIN_FAN    = 15   # 排风扇
PIN_WINDOW = 14   # 窗户推杆
PIN_BUZZER = 25   # 蜂鸣器

# ---------- 状态分级阈值 ----------
GAS_THRESHOLDS  = (300, 1000)   # <300 安全, <1000 预警, 否则危险
TEMP_THRESHOLDS = (28, 35)      # <28 正常, <35 偏高, 否则过高

# ---------- 安全硬阈值旁路 (不依赖 RL 的绝对兜底, 构成双保险) ----------
HARD_GAS_LIMIT  = 1500   # 燃气 ADC 原始值绝对上限 -> 强制紧急切断
HARD_TEMP_LIMIT = 50     # 温度绝对上限(℃) -> 强制至少预警处置
# 水浸为二值信号, 触发(water==1)即视为危险, 直接旁路

# ---------- 强化学习参数 ----------
N_GAS, N_SMOKE, N_TEMP, N_PERSON, N_WATER = 3, 3, 3, 2, 2
N_ACTION = 4
ALPHA, GAMMA, EPSILON = 0.1, 0.9, 0.1
Q_TABLE_FILE = "q_table.json"

# ---------- 网络与云端 (巴法云 MQTT) ----------
# ⚠️ 安全：真实凭据不要写在本文件里！请在本目录创建 config_local.py（已被 .gitignore 忽略），
#    填入你的 WiFi / 巴法云 UID，例如：
#        WIFI_SSID = "MyWiFiRD"
#        WIFI_PASSWORD = "你的密码"
#        MQTT_UID = "你的bemfa UID"
#    未创建 config_local.py 时使用下面的占位符，无法真正联网（仅 PC 模拟可跑）。
WIFI_SSID = "YOUR_WIFI_SSID"
WIFI_PASSWORD = "YOUR_WIFI_PASSWORD"
MQTT_SERVER = "mqtt.bemfa.com"
MQTT_PORT = 9501
MQTT_UID = "YOUR_BEMFA_UID"
DEVICE_TOPIC = "DHT004"
SERVO_CONTROL_TOPIC = "bOinMmwak003"
FAN_CONTROL_TOPIC   = "bOinMmwakfan003"

# 若存在本地私密配置 config_local.py，则用其中真实凭据覆盖上面的占位符（该文件不进版本库）
try:
    from config_local import *  # noqa: F401,F403
except ImportError:
    pass

# ---------- 运行节奏 ----------
LOOP_PERIOD_S = 0.2          # 决策循环周期(秒)
PUBLISH_PERIOD_S = 2.0       # 数据上报周期(秒)
Q_SAVE_PERIOD_LOOPS = 50     # 每多少轮保存一次 Q 表

# ===================== 时间兼容层 (ESP32 / PC) =====================
try:
    import utime as _time
    def now_ms(): return _time.ticks_ms()
    def diff_ms(a, b): return _time.ticks_diff(a, b)
    def sleep_s(s): _time.sleep(s)
except ImportError:
    import time as _time
    def now_ms(): return int(_time.monotonic() * 1000)
    def diff_ms(a, b): return a - b
    def sleep_s(s): _time.sleep(s)


def level(value, thresholds):
    """将连续量按阈值映射到 0/1/2 等级。"""
    for i, th in enumerate(thresholds):
        if value < th:
            return i
    return len(thresholds)
