#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
路线播放器 - 播放录制的点击轨迹
(已移除保活阶段，加载后立即执行)
增加功能：坐标抖动 + 中点插入（排除特殊点）
"""
import json
import time
import ctypes
import threading
import random
from pathlib import Path
from pynput import keyboard, mouse
from pynput.keyboard import Key, Controller as KeyboardController
import pygetwindow as gw

# 配置常量
CONFIG_FILE = "config.json"
DEFAULT_CONFIG = {
    "step_interval": 1.0,
    "loop_count": 10,
    "point_to_button_delay": 1.0,
    "button_to_enter_delay": 0.5,
    "jitter_range": 3,
    "midpoint_probability": 0.15
}

# 全局变量
stop_program = False


def set_dpi_awareness():
    """设置DPI感知"""
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except:
            pass


def load_config():
    """加载配置文件"""
    config_path = Path(CONFIG_FILE)
    if config_path.exists():
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
            print(f"[INFO] 已加载配置文件: {CONFIG_FILE}")
            return config
        except Exception as e:
            print(f"[WARNING] 配置文件读取失败: {e}，使用默认配置")
            return DEFAULT_CONFIG.copy()
    else:
        print(f"[INFO] 配置文件不存在，创建默认配置")
        try:
            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump(DEFAULT_CONFIG, f, indent=4, ensure_ascii=False)
            return DEFAULT_CONFIG.copy()
        except Exception as e:
            return DEFAULT_CONFIG.copy()


def find_aisi_window():
    """查找爱思助手窗口"""
    try:
        windows = gw.getWindowsWithTitle('爱思助手')
        target_window = None
        for w in windows:
            if w.title and "爱思助手" in w.title:
                target_window = w
                break
        if target_window:
            return target_window
        else:
            print("[ERROR] 未找到爱思助手窗口")
            return None
    except Exception as e:
        print(f"[ERROR] 查找窗口失败: {e}")
        return None


def force_activate_window(window):
    """【核弹级】暴力激活窗口"""
    hwnd = window._hWnd
    user32 = ctypes.windll.user32

    foreground_hwnd = user32.GetForegroundWindow()
    foreground_thread_id = user32.GetWindowThreadProcessId(foreground_hwnd, None)
    target_thread_id = user32.GetWindowThreadProcessId(hwnd, None)

    if foreground_thread_id != target_thread_id:
        user32.AttachThreadInput(foreground_thread_id, target_thread_id, True)

    try:
        if window.isMinimized:
            user32.ShowWindow(hwnd, 9)
            time.sleep(0.1)
        user32.SetForegroundWindow(hwnd)
        user32.BringWindowToTop(hwnd)
        user32.SwitchToThisWindow(hwnd, True)
        print("[INFO] 窗口强制切换成功")
    except Exception as e:
        print(f"[WARNING] 窗口切换失败 ({e})")
    finally:
        if foreground_thread_id != target_thread_id:
            user32.AttachThreadInput(foreground_thread_id, target_thread_id, False)


def list_route_files():
    """列出所有路线文件"""
    routes_dir = Path("routes")
    if not routes_dir.exists():
        routes_dir = Path(".")
    json_files = [f for f in routes_dir.glob('*.json') if f.name != 'config.json']
    return sorted(json_files)


def select_route_file():
    """让用户选择路线"""
    route_files = list_route_files()
    if not route_files:
        print("[ERROR] 没有找到任何路线文件（.json）")
        return None
    print("\n" + "=" * 50)
    print("可用的路线文件:")
    print("=" * 50)
    for idx, file in enumerate(route_files, 1):
        print(f"  [{idx}] {file.name}")
    print("=" * 50)
    while True:
        try:
            choice = input("请选择路线编号 (输入数字): ").strip()
            if not choice: continue
            choice_num = int(choice)
            if 1 <= choice_num <= len(route_files):
                selected_file = route_files[choice_num - 1]
                print(f"\n[INFO] 已选择: {selected_file.name}")
                return selected_file
            else:
                print(f"[ERROR] 请输入 1-{len(route_files)} 之间的数字")
        except ValueError:
            print("[ERROR] 请输入有效的数字")
        except KeyboardInterrupt:
            return None


def load_route(route_file):
    """加载路线数据（返回完整JSON，包含confirm_button）"""
    try:
        with open(route_file, 'r', encoding='utf-8') as f:
            json_content = json.load(f)

        if isinstance(json_content, dict):
            if 'confirm_button' not in json_content:
                print("[WARNING] JSON中缺少 'confirm_button' 字段")
            if 'coordinates' not in json_content:
                raise ValueError("JSON格式不正确：缺少 'coordinates' 字段")
            print(f"[INFO] 成功加载路线，包含 {len(json_content['coordinates'])} 个点")
            return json_content
        elif isinstance(json_content, list):
            print(f"[WARNING] 检测到旧版本格式")
            return {"coordinates": json_content, "confirm_button": None}
        else:
            raise ValueError("JSON格式不正确")
    except Exception as e:
        print(f"[ERROR] 加载失败: {e}")
        return None


def apply_jitter(x, y, jitter_range):
    """对坐标应用随机抖动"""
    if jitter_range <= 0:
        return x, y
    offset_x = random.randint(-jitter_range, jitter_range)
    offset_y = random.randint(-jitter_range, jitter_range)
    return x + offset_x, y + offset_y


def calculate_midpoint(point_a, point_b):
    """计算两点的中点"""
    mid_x = (point_a['x'] + point_b['x']) // 2
    mid_y = (point_a['y'] + point_b['y']) // 2
    return {'x': mid_x, 'y': mid_y}


def is_special_transition(idx, total_points):
    """
    判断当前点到下一个点是否为特殊过渡（不允许插入中点）
    特殊点：
    1. 倒数第二个点 -> 最后一个点 (idx == total_points - 2)
    2. 最后一个点 -> 第一个点 (idx == total_points - 1，这个在循环中会特殊处理)
    3. 第一个点 -> 第二个点 (idx == 0)
    """
    if idx == 0:  # 第一个点 -> 第二个点
        return True
    if idx == total_points - 2:  # 倒数第二个点 -> 最后一个点
        return True
    return False


def click_at_position(x, y):
    """点击指定位置"""
    try:
        mouse_controller = mouse.Controller()
        mouse_controller.position = (x, y)
        mouse_controller.click(mouse.Button.left, 1)
        return True
    except Exception as e:
        print(f"[ERROR] 点击失败: {e}")
        return False


def press_enter():
    """模拟按下 Enter 键"""
    try:
        kb = KeyboardController()
        kb.press(Key.enter)
        kb.release(Key.enter)
        return True
    except Exception as e:
        print(f"[ERROR] 按键失败: {e}")
        return False


def execute_single_point(window_x, window_y, point, button_pos, config, point_label):
    """
    执行单个点的完整流程（点击轨迹点 -> 等待 -> 点按钮 -> 等待 -> Enter）
    """
    global stop_program

    jitter_range = config.get('jitter_range', 3)
    point_to_button_delay = config.get('point_to_button_delay', 1.0)
    button_to_enter_delay = config.get('button_to_enter_delay', 0.5)

    # 计算绝对坐标并添加抖动
    abs_x = window_x + point['x']
    abs_y = window_y + point['y']
    jittered_x, jittered_y = apply_jitter(abs_x, abs_y, jitter_range)

    # 步骤1: 点击轨迹点
    if click_at_position(jittered_x, jittered_y):
        print(f"  {point_label} 点击 ({jittered_x}, {jittered_y})")
    else:
        print(f"  [ERROR] 轨迹点点击失败")
        return False

    # 步骤2: 等待
    time.sleep(point_to_button_delay)

    # 步骤3: 点击按钮
    button_x, button_y = apply_jitter(button_pos[0], button_pos[1], jitter_range)
    if click_at_position(button_x, button_y):
        print(f"       -> 点击按钮 ({button_x}, {button_y})")
    else:
        print(f"       [ERROR] 按钮点击失败")

    # 步骤4: 等待
    time.sleep(button_to_enter_delay)

    # 步骤5: Enter
    if press_enter():
        print(f"       -> 按下 Enter")
    else:
        print(f"       [ERROR] Enter 失败")

    return True


def execute_route(window, route_json, config):
    """执行路线逻辑（含抖动 + 中点插入，排除特殊点）"""
    global stop_program

    coordinates = route_json.get('coordinates', [])
    confirm_button = route_json.get('confirm_button')

    if not coordinates:
        print("[ERROR] 路线数据为空")
        return

    if not confirm_button:
        print("[ERROR] 缺少按钮坐标")
        return

    # 读取配置
    loop_count = config.get('loop_count', 10)
    midpoint_prob = config.get('midpoint_probability', 0.15)
    jitter_range = config.get('jitter_range', 3)

    # 强制跳转窗口
    print("\n正在切换到爱思助手窗口...")
    force_activate_window(window)
    time.sleep(0.5)

    # 获取窗口位置
    window_rect = window.box
    window_x, window_y = window_rect.left, window_rect.top

    # 计算按钮绝对坐标
    button_abs_x = window_x + confirm_button['x']
    button_abs_y = window_y + confirm_button['y']

    total_points = len(coordinates)

    print("\n" + "=" * 50)
    print("开始执行路线")
    print("=" * 50)
    print(f"循环次数: {loop_count}")
    print(f"轨迹点数: {total_points}")
    print(f"抖动范围: ±{jitter_range} 像素")
    print(f"中点概率: {midpoint_prob * 100:.1f}% (排除特殊点)")
    print("[INFO] 按下 F12 可随时终止")
    print("=" * 50 + "\n")

    total_clicks = 0

    for loop in range(1, loop_count + 1):
        if stop_program:
            break

        print(f"\n[INFO] 第 {loop}/{loop_count} 圈")

        for idx in range(total_points):
            if stop_program:
                break

            current_point = coordinates[idx]

            # 判断是否需要插入中点
            should_insert_midpoint = False

            if idx < total_points - 1:  # 不是最后一个点
                next_point = coordinates[idx + 1]

                # 检查是否为特殊过渡
                if not is_special_transition(idx, total_points):
                    # 按概率决定是否插入中点
                    if random.random() < midpoint_prob:
                        should_insert_midpoint = True

            # 如果需要插入中点
            if should_insert_midpoint:
                midpoint = calculate_midpoint(current_point, next_point)
                print(f"  [中点插入] 在点{idx + 1}和点{idx + 2}之间")

                # 先执行当前点
                execute_single_point(
                    window_x, window_y,
                    current_point,
                    (button_abs_x, button_abs_y),
                    config,
                    f"[{idx + 1}]"
                )
                total_clicks += 1

                # 再执行中点
                execute_single_point(
                    window_x, window_y,
                    midpoint,
                    (button_abs_x, button_abs_y),
                    config,
                    f"[{idx + 1}.5 中点]"
                )
                total_clicks += 1

                continue  # 跳过下面的正常执行

            # 正常执行当前点
            execute_single_point(
                window_x, window_y,
                current_point,
                (button_abs_x, button_abs_y),
                config,
                f"[{idx + 1}]"
            )
            total_clicks += 1

        if stop_program:
            break

        # 注意：最后一个点 -> 第一个点的过渡是自动的（循环结构），不需要单独处理

    print(f"\n[INFO] 执行完成，共点击 {total_clicks} 次")


def keyboard_listener():
    """监听 F12 终止"""
    global stop_program

    def on_press(key):
        global stop_program
        try:
            if key == keyboard.Key.f12:
                stop_program = True
                print("\n[INFO] 检测到 F12，正在停止...")
                return False
        except AttributeError:
            pass

    with keyboard.Listener(on_press=on_press) as listener:
        listener.join()


def main():
    """主函数"""
    global stop_program
    print("=" * 50)
    print("路线播放器 - Route Player")
    print("=" * 50)

    set_dpi_awareness()
    config = load_config()

    route_file = select_route_file()
    if not route_file: return

    route_json = load_route(route_file)
    if not route_json: return

    window = find_aisi_window()
    if not window: return

    keyboard_thread = threading.Thread(target=keyboard_listener, daemon=True)
    keyboard_thread.start()

    try:
        if not stop_program:
            execute_route(window, route_json, config)
    except Exception as e:
        print(f"\n[ERROR] 运行错误: {e}")
    finally:
        stop_program = True
        print("\n程序结束")
        input("按回车键退出...")


if __name__ == "__main__":
    main()