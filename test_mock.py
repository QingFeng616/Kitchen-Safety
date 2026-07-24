# PC 端无硬件测试: 验证 Q-Learning 决策逻辑, 无需 ESP32
# 运行: 在 code/ 目录执行  python test_mock.py
import random
from rl import (encode_state, select_action, calculate_reward, update_q,
                N_STATE, N_ACTION)


def train(qt, episodes=3000):
    for _ in range(episodes):
        gas = random.randint(0, 2)
        smoke = gas
        temp = random.randint(0, 2)
        person = random.randint(0, 1)
        water = random.randint(0, 1)
        s = encode_state(gas, smoke, temp, person, water)
        a = select_action(s, qt, epsilon=0.2)
        r = calculate_reward(gas, smoke, temp, person, water, a)
        s2 = encode_state(gas, smoke, temp, person, water)
        update_q(qt, s, a, r, s2)


def test():
    qt = [[0.0] * N_ACTION for _ in range(N_STATE)]
    train(qt, 3000)
    s_danger = encode_state(2, 2, 1, 1, 0)
    best_danger = max(range(N_ACTION), key=lambda a: qt[s_danger][a])
    s_safe = encode_state(0, 0, 0, 0, 0)
    best_safe = max(range(N_ACTION), key=lambda a: qt[s_safe][a])
    print("危险状态 Q:", [round(x, 2) for x in qt[s_danger]])
    print("正常状态 Q:", [round(x, 2) for x in qt[s_safe]])
    print("危险场景最优动作(期望>=2):", best_danger)
    print("正常场景最优动作(期望=0):", best_safe)
    assert best_danger >= 2, "危险场景应触发关阀/紧急动作"
    assert best_safe == 0, "正常场景应保持静默"
    print("\n[OK] 测试通过: 决策逻辑符合预期")


if __name__ == "__main__":
    test()
