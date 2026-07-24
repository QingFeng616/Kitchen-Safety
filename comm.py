# ===================== 通信层 (MQTT / 巴法云) =====================
try:
    from umqtt.simple import MQTTClient
    _REAL_MQTT = True
except ImportError:
    _REAL_MQTT = False
try:
    import network
    _REAL_NET = True
except ImportError:
    _REAL_NET = False
try:
    import ujson as json
except ImportError:
    import json

from config import (WIFI_SSID, WIFI_PASSWORD, MQTT_SERVER, MQTT_PORT, MQTT_UID,
                    DEVICE_TOPIC, SERVO_CONTROL_TOPIC, FAN_CONTROL_TOPIC, sleep_s)
from actuators import remote_set_servo, set_fan

mqtt_client = None


def _on_message(topic, msg):
    topic_s = topic.decode() if isinstance(topic, (bytes, bytearray)) else str(topic)
    msg_s = msg.decode().strip() if isinstance(msg, (bytes, bytearray)) else str(msg).strip()
    if topic_s == SERVO_CONTROL_TOPIC:
        try:
            angle = int(msg_s)
            if 0 <= angle <= 180:
                remote_set_servo(angle)
                print(f"[MQTT] 远程控阀 -> {angle}°")
            else:
                print("[MQTT] 角度越界 0-180")
        except ValueError:
            print("[MQTT] 消息非整数角度")
    elif topic_s == FAN_CONTROL_TOPIC:
        on = msg_s.lower() in ("on", "1", "true")
        set_fan(on)
        print(f"[MQTT] 远程排风 -> {'ON' if on else 'OFF'}")


def ensure_wifi():
    if not _REAL_NET:
        print("[NET-MOCK] 跳过 WiFi 连接 (PC 模拟)")
        return False
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if wlan.isconnected():
        return True
    print("连接 WiFi:", WIFI_SSID)
    wlan.connect(WIFI_SSID, WIFI_PASSWORD)
    for _ in range(20):
        if wlan.isconnected():
            print("WiFi 已连接:", wlan.ifconfig())
            return True
        sleep_s(0.5)
    print("WiFi 连接失败")
    return False


def connect_mqtt(max_retry=5):
    global mqtt_client
    if not _REAL_MQTT:
        print("[MQTT-MOCK] 跳过真实 MQTT 连接 (PC 模拟)")
        return False
    backoff = 1
    for attempt in range(max_retry):
        try:
            client = MQTTClient(client_id=MQTT_UID, server=MQTT_SERVER, port=MQTT_PORT, keepalive=60)
            client.set_callback(_on_message)
            client.connect()
            # 仅订阅远程控制主题(自身上报主题无需订阅, 避免回环)
            client.subscribe(SERVO_CONTROL_TOPIC)
            client.subscribe(FAN_CONTROL_TOPIC)
            mqtt_client = client
            print("MQTT 连接成功")
            return True
        except Exception as e:
            print(f"MQTT 连接失败({attempt + 1}/{max_retry}): {e}, {backoff}s 后重试")
            sleep_s(backoff)
            backoff = min(backoff * 2, 30)
    return False


def publish_state(payload):
    global mqtt_client
    if mqtt_client is None:
        if not _REAL_MQTT:
            print(f"[MQTT-MOCK] 上报: {json.dumps(payload)}")
            return
        if not connect_mqtt():      # 运行期断线 -> 自动重连
            return
    try:
        mqtt_client.publish(DEVICE_TOPIC, json.dumps(payload))
        print(f"[MQTT] 上报: {json.dumps(payload)}")
    except Exception as e:
        print("[MQTT] 上报失败, 触发重连:", e)
        mqtt_client = None


def check_messages():
    global mqtt_client
    if mqtt_client is None:
        return
    try:
        mqtt_client.check_msg()
    except Exception as e:
        print("[MQTT] 收消息失败, 触发重连:", e)
        mqtt_client = None
