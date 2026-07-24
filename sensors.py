# ===================== 传感器采集 =====================
from hal import read_gas_raw, read_dht, read_pir, read_water


def read_all(skip_dht=False):
    """返回 (gas_raw, temp, humi, person, water)。DHT 失败则 temp/humi 为 None。
    skip_dht=True 时跳过 DHT 测量(避免连续测量间隔<1s失败), 温度沿用上次值。"""
    gas_raw = read_gas_raw()
    temp, humi = (None, None) if skip_dht else read_dht()
    person = read_pir()
    water = read_water()
    return gas_raw, temp, humi, person, water
