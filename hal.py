# ===================== 硬件抽象层 (HAL) =====================
# ESP32(MicroPython) 上驱动真实外设；PC 上返回模拟数据。
# 目的：让传感/决策/通信逻辑与具体硬件解耦，可在无开发板环境运行与测试。

import random
from config import (PIN_MQ2, PIN_DHT, PIN_PIR, PIN_WATER,
                    PIN_SERVO, PIN_FAN, PIN_WINDOW, PIN_BUZZER)

try:
    from machine import Pin, PWM, ADC
    import dht
    _REAL_HW = True
except ImportError:
    _REAL_HW = False

if _REAL_HW:
    _servo  = PWM(Pin(PIN_SERVO), freq=50)
    _fan    = Pin(PIN_FAN, Pin.OUT)
    _window = Pin(PIN_WINDOW, Pin.OUT)
    _beep   = Pin(PIN_BUZZER, Pin.OUT)
    _mq2    = ADC(Pin(PIN_MQ2)); _mq2.atten(ADC.ATTN_11DB)
    _pir    = Pin(PIN_PIR, Pin.IN)
    _water  = Pin(PIN_WATER, Pin.IN, Pin.PULL_UP)
    _dht    = dht.DHT11(Pin(PIN_DHT))

_beep_state = 0


def set_servo(angle):
    angle = max(0, min(180, angle))
    duty = int(26 + (angle / 180) * (128 - 26))
    if _REAL_HW:
        _servo.duty(duty)
    print(f"[HAL] 舵机 -> {angle}° (关阀={angle >= 90})")


def set_fan(on):
    if _REAL_HW:
        _fan.value(1 if on else 0)
    print(f"[HAL] 排风扇 {'ON' if on else 'OFF'}")


def set_window(on):
    if _REAL_HW:
        _window.value(1 if on else 0)
    print(f"[HAL] 窗户 {'OPEN' if on else 'CLOSE'}")


def set_buzzer(on):
    global _beep_state
    if on:
        _beep_state ^= 1
        if _REAL_HW:
            _beep.value(_beep_state)
    else:
        _beep_state = 0
        if _REAL_HW:
            _beep.value(0)


def read_gas_raw():
    if _REAL_HW:
        return _mq2.read()
    # 模拟：多数为安全，少量预警/危险
    return random.choice([150, 250, 420, 800, 1200, 1300])


def read_dht():
    if _REAL_HW:
        try:
            _dht.measure()
            return _dht.temperature(), _dht.humidity()
        except Exception as e:
            print("[HAL] DHT 读取失败:", e)
            return None, None
    return random.choice([(26, 42), (30, 50), (38, 60), (40, 65)])


def read_pir():
    if _REAL_HW:
        return _pir.value()
    return random.choice([0, 0, 1])


def read_water():
    if _REAL_HW:
        return 1 - _water.value()
    return random.choice([0, 0, 1])
