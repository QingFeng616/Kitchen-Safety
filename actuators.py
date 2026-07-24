# ===================== 执行器控制 =====================
from hal import set_servo, set_fan, set_window, set_buzzer

# 动作定义: 0 静默 / 1 排风 / 2 关阀+开窗+报警 / 3 紧急全切断+强排
def all_off():
    set_fan(False)
    set_window(False)
    set_buzzer(False)
    set_servo(0)


def execute_action(action_code):
    if action_code == 0:
        set_fan(False)
        set_window(False)
        set_buzzer(False)
        set_servo(0)            # 恢复开阀(静默监测态)
    elif action_code == 1:
        set_fan(True)            # 仅排风
    elif action_code == 2:
        set_servo(90)            # 关燃气阀
        set_window(True)         # 开窗
        set_fan(True)            # 排风
        set_buzzer(True)         # 本地报警
        print("[ACT] 动作2: 关阀+开窗+排风+报警")
    elif action_code == 3:
        set_servo(90)            # 关燃气阀
        set_window(True)         # 开窗
        set_fan(True)            # 强排风
        set_buzzer(True)         # 持续报警
        set_buzzer(True)         # 二次触发, 紧急蜂鸣更强
        print("[ACT] 动作3: 紧急全切断+强排+持续报警")
    return action_code


def remote_set_servo(angle):
    """供云端下发远程控阀调用。"""
    set_servo(angle)
