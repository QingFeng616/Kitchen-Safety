# ===================== Q-Learning 决策 =====================
import random
try:
    import ujson as json
except ImportError:
    import json
try:
    import uos as os
except ImportError:
    import os

from config import (N_GAS, N_SMOKE, N_TEMP, N_PERSON, N_WATER,
                    N_ACTION, ALPHA, GAMMA, EPSILON, Q_TABLE_FILE)

N_STATE = N_GAS * N_SMOKE * N_TEMP * N_PERSON * N_WATER  # 108


def _seed_safety_prior(qt):
    """冷启动安全先验：危险/预警状态预置处置动作为高 Q，保证未训练也能即时响应泄漏。
    这是安全关键系统的标准做法(安全默认策略)，避免空 Q 表时给出'静默'导致泄漏不处置。"""
    for gas in range(N_GAS):
        for smoke in range(N_SMOKE):
            for temp in range(N_TEMP):
                for person in range(N_PERSON):
                    for water in range(N_WATER):
                        s = encode_state(gas, smoke, temp, person, water)
                        danger = max(gas, smoke)
                        if danger >= 2 or temp >= 2 or water == 1:
                            # 危险: 偏向动作2(关阀+开窗+排风); 动作3更高保证紧急兜底
                            qt[s][2] = max(qt[s][2], 5.0)
                            qt[s][3] = max(qt[s][3], 6.0)
                        elif danger == 1 or temp == 1:
                            # 预警: 偏向动作1(排风)以稀释气体/降温
                            qt[s][1] = max(qt[s][1], 2.0)
    return qt


def load_q_table():
    try:
        if Q_TABLE_FILE in os.listdir():
            with open(Q_TABLE_FILE) as f:
                return json.load(f)
    except Exception as e:
        print("[RL] Q表加载失败, 重新初始化:", e)
    # 全新表: 注入安全先验后再返回
    print("[RL] 初始化全新 Q 表并注入安全先验(冷启动默认安全策略)")
    return _seed_safety_prior([[0.0 for _ in range(N_ACTION)] for _ in range(N_STATE)])


def save_q_table(qt):
    try:
        with open(Q_TABLE_FILE, "w") as f:
            json.dump(qt, f)
    except Exception as e:
        print("[RL] Q表保存失败:", e)


def encode_state(gas, smoke, temp, person, water):
    return (((gas * N_SMOKE + smoke) * N_TEMP + temp) * N_PERSON + person) * N_WATER + water


def select_action(state, q_table, epsilon=EPSILON):
    if random.random() < epsilon:
        return random.randint(0, N_ACTION - 1)
    return q_table[state].index(max(q_table[state]))


def calculate_reward(gas, smoke, temp, person, water, action):
    reward = 0
    danger = max(gas, smoke)            # 燃气或烟雾任一致险
    # 隐患消除奖励
    if danger >= 2 and action >= 2:
        reward += 12
    elif danger == 1 and action >= 1:
        reward += 4
    # 误关阀惩罚 (无危险却关阀/开窗)
    if danger == 0 and action >= 2:
        reward -= 9
    # 高温额外处置奖励
    if temp >= 2 and action >= 2:
        reward += 2
    # 能耗惩罚
    if action == 1:
        reward -= 1
    elif action >= 2:
        reward -= 2
    return reward


def update_q(q_table, state, action, reward, next_state, alpha=ALPHA, gamma=GAMMA):
    best_next = max(q_table[next_state])
    q_table[state][action] = (1 - alpha) * q_table[state][action] + alpha * (reward + gamma * best_next)
    return q_table
