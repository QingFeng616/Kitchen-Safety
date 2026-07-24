# ===================== 主循环 (状态机) =====================
from config import (GAS_THRESHOLDS, TEMP_THRESHOLDS, level,
                    LOOP_PERIOD_S, PUBLISH_PERIOD_S, Q_SAVE_PERIOD_LOOPS,
                    HARD_GAS_LIMIT, HARD_TEMP_LIMIT,
                    now_ms, diff_ms, sleep_s)
from sensors import read_all
from actuators import all_off, execute_action
from rl import (load_q_table, save_q_table, encode_state, select_action,
                calculate_reward, update_q, N_STATE, N_ACTION)
from comm import ensure_wifi, connect_mqtt, publish_state, check_messages

# ---------- 看门狗 (WDT) ----------
# ESP32 真实硬件启用硬件看门狗, 循环卡死时自动复位; PC 模拟环境无 machine.WDT 则跳过。
try:
    from machine import WDT
    _wdt = WDT(timeout=5000)   # 5 秒超时
    print("[WDT] 看门狗已启用 (5s)")
except Exception:
    _wdt = None
    print("[WDT] 未启用 (PC 模拟)")


def _classify(gas_raw, temp):
    gas_state = level(gas_raw, GAS_THRESHOLDS)
    smoke_state = gas_state          # 简化：烟雾随燃气等级（可换独立传感器）
    temp_state = level(temp, TEMP_THRESHOLDS) if temp is not None else 0
    return gas_state, smoke_state, temp_state


def main():
    q_table = load_q_table()
    ensure_wifi()
    connect_mqtt()
    all_off()
    last_pub = now_ms()
    last_temp = 26
    loop_cnt = 0

    print(">>> 系统启动, 状态空间 =", N_STATE, "动作空间 =", N_ACTION)
    while True:
        if _wdt:
            _wdt.feed()        # 喂狗: 任一循环卡死超过 5s 将由硬件复位
        # 1) 采集
        gas_raw, temp, humi, person, water = read_all()
        if temp is None:
            temp = last_temp
        else:
            last_temp = temp

        gas_state, smoke_state, temp_state = _classify(gas_raw, temp)

        # 2) 决策 (Q-Learning 在线推理)
        cur_state = encode_state(gas_state, smoke_state, temp_state, person, water)
        action = select_action(cur_state, q_table)

        # 2.5) 硬阈值旁路：不依赖 RL 的绝对安全兜底 (双保险)
        #      传感器突破物理硬限时, 强制至少升级到紧急切断(动作3),
        #      即使 RL 给出保守动作也安全放行, 保证极端情况兜底。
        if gas_raw > HARD_GAS_LIMIT or water == 1 or (temp is not None and temp > HARD_TEMP_LIMIT):
            action = max(action, 3)

        # 3) 执行
        execute_action(action)

        # 4) 重新采样得到真实 next_state (跳过 DHT 避免连续测量<1s失败)
        gas_raw2, temp2, humi2, person2, water2 = read_all(skip_dht=True)
        if temp2 is not None:
            temp = temp2
        gas_state2, smoke_state2, temp_state2 = _classify(gas_raw2, temp)
        next_state = encode_state(gas_state2, smoke_state2, temp_state2, person2, water2)

        # 5) 学习
        reward = calculate_reward(gas_state, smoke_state, temp_state, person, water, action)
        update_q(q_table, cur_state, action, reward, next_state)

        # 6) 上报
        if diff_ms(now_ms(), last_pub) >= PUBLISH_PERIOD_S * 1000:
            publish_state({
                "temp": temp, "humi": humi, "person": person,
                "gas": gas_raw, "water": water,
                "state": cur_state, "action": action, "reward": reward,
            })
            check_messages()
            last_pub = now_ms()

        # 7) 周期持久化 Q 表
        loop_cnt += 1
        if loop_cnt % Q_SAVE_PERIOD_LOOPS == 0:
            save_q_table(q_table)

        print(f"state={cur_state} action={action} reward={reward} next={next_state}")
        sleep_s(LOOP_PERIOD_S)


if __name__ == "__main__":
    main()
