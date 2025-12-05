import ctypes
import json
import os
import time
from pathlib import Path

import pygetwindow as gw
from pynput import mouse, keyboard

# ====================
# 环境准备：Windows DPI 缩放设置
# ====================
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except:
    ctypes.windll.user32.SetProcessDPIAware()

# ====================
# 全局变量
# ====================
window_left = 0
window_top = 0
raw_clicks = []  # 存储所有原始点击数据
is_recording = False
is_running = True


def find_window():
    """寻找标题包含'爱思助手'的窗口"""
    print("正在寻找 '爱思助手' 窗口...")
    windows = gw.getAllWindows()
    target_window = None
    for window in windows:
        if window.title and "爱思助手" in window.title:
            target_window = window
            break

    if target_window is None:
        print("错误：找不到标题包含 '爱思助手' 的窗口！")
        return None

    print(f"找到窗口: {target_window.title}")
    return target_window


def force_activate_window(window):
    """
    【核弹级】暴力激活窗口
    使用 AttachThreadInput 欺骗 Windows 机制，强制抢占焦点
    """
    hwnd = window._hWnd
    user32 = ctypes.windll.user32

    # 1. 获取当前前台窗口的句柄
    foreground_hwnd = user32.GetForegroundWindow()

    # 2. 获取当前前台窗口的线程ID
    foreground_thread_id = user32.GetWindowThreadProcessId(foreground_hwnd, None)

    # 3. 获取目标窗口（爱思助手）的线程ID
    target_thread_id = user32.GetWindowThreadProcessId(hwnd, None)

    # 4. 如果线程不同，进行挂靠（Attach）
    # 这一步是骗过 Windows，让系统以为我们是前台程序的一部分
    if foreground_thread_id != target_thread_id:
        user32.AttachThreadInput(foreground_thread_id, target_thread_id, True)

    try:
        # 5. 如果最小化了，强制还原
        if window.isMinimized:
            user32.ShowWindow(hwnd, 9)  # SW_RESTORE
            time.sleep(0.1)

        # 6. 强制置顶
        user32.SetForegroundWindow(hwnd)
        user32.BringWindowToTop(hwnd)

        # 7. 再次尝试 SwitchToThisWindow 作为双重保险
        user32.SwitchToThisWindow(hwnd, True)

        print("窗口强制切换成功")

    except Exception as e:
        print(f"窗口切换出现异常: {e}")

    finally:
        # 8. 解除挂靠（非常重要，否则会影响系统输入）
        if foreground_thread_id != target_thread_id:
            user32.AttachThreadInput(foreground_thread_id, target_thread_id, False)


def on_click(x, y, button, pressed):
    """鼠标点击事件处理"""
    global is_recording, window_left, window_top, raw_clicks
    if button == button.left and pressed and is_recording:
        x_relative = x - window_left
        y_relative = y - window_top

        raw_clicks.append({"x": x_relative, "y": y_relative})

        # 打印提示信息
        count = len(raw_clicks)
        if count == 1:
            print(f"【已记录按钮】修改虚拟定位按钮: ({x_relative}, {y_relative})")
            print(">>> 现在开始点击地图上的路径点...")
        else:
            print(f"路径点 {count - 1}: ({x_relative}, {y_relative})")

    return True


def on_press(key):
    """键盘按键事件处理"""
    global is_running, is_recording
    if key == keyboard.Key.f12:
        if is_recording:
            print("\nF12键按下，停止录制...")
            is_recording = False
            is_running = False
            return False
    return True


def save_coordinates(route_name, clicks):
    """保存坐标到JSON文件"""
    if len(clicks) < 2:
        print("\n[错误] 数据不足！至少需要点击一次按钮和一次地图点。")
        return

    # 分离数据：第一个点是按钮，剩下的是路径
    confirm_btn = clicks[0]
    path_coords = clicks[1:]

    save_dir = Path("routes")
    save_dir.mkdir(exist_ok=True)
    file_path = save_dir / f"{route_name}.json"

    data = {
        "route_name": route_name,
        "confirm_button": confirm_btn,  # 新增：按钮坐标
        "coordinates": path_coords,  # 剩余的才是路径
        "total_points": len(path_coords)
    }

    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"坐标已保存到: {file_path}")
    print(f"  - 按钮坐标: {confirm_btn}")
    print(f"  - 路径点数: {len(path_coords)}")


def main():
    """主函数"""
    global window_left, window_top, is_recording, raw_clicks

    print("=" * 50)
    print("智能体育自动定位 - 录制工具")
    print("=" * 50)

    # 1. 找窗口
    window = find_window()
    if window is None:
        input("\n按回车键退出...")
        return

    # 2. 输入名称
    print("\n" + "=" * 50)
    route_name = input("请输入路线名称: ").strip()
    if not route_name:
        print("错误：路线名称不能为空！")
        return

    # 3. 切换窗口
    print("\n正在强制切换到爱思助手窗口...")
    force_activate_window(window)

    time.sleep(0.5)
    window_left = window.left
    window_top = window.top

    # 4. 开始录制
    print("\n" + "=" * 50)
    print("【开始录制】")
    print("!!! 重要步骤 !!!")
    print("1. 请先点击一次【修改虚拟定位】按钮")
    print("2. 然后再开始点击地图上的路径")
    print("3. 完成后按 F12 结束")
    print("=" * 50)

    is_recording = True
    mouse_listener = mouse.Listener(on_click=on_click)
    keyboard_listener = keyboard.Listener(on_press=on_press)
    mouse_listener.start()
    keyboard_listener.start()

    try:
        while is_running:
            time.sleep(0.1)
    except KeyboardInterrupt:
        pass

    mouse_listener.stop()
    keyboard_listener.stop()

    if raw_clicks:
        print("\n" + "=" * 50)
        save_coordinates(route_name, raw_clicks)
    else:
        print("\n警告：没有记录到任何点击！")

    print("\n" + "=" * 50)
    input("录制完成，按回车键退出...")


if __name__ == "__main__":
    main()