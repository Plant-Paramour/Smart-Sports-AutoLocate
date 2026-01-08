# Smart-Sports-AutoLocate

<div align="center">

**🏃 基于爱思助手虚拟定位的自动化运动轨迹模拟工具**

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![Platform](https://img.shields.io/badge/Platform-Windows-lightgrey.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)

</div>

---

## 📖 项目简介

这是一个基于 Python 开发的**桌面自动化工具**，能够录制并回放用户在爱思助手虚拟定位界面的点击轨迹。

### 🎯 开发初衷

本项目最初是为了探索"如何通过技术手段解决**智慧体育**打卡问题"而诞生的学习项目。利用爱思助手的虚拟定位功能，配合自动化脚本，可以实现轨迹的自动模拟。

实测可以用于**各种微信小程序**（如**智慧体育**）、**乐跑**、**KEEP**……

**⚠️ 重要声明：**
- 本项目**纯属技术学习与探索**，是我在学习桌面自动化、Windows API、坐标系统等知识过程中的实践产物
- **我不鼓励任何人使用此工具逃避体育锻炼**
- 体育锻炼关乎健康，锻炼身体就是对健康最好的投资
- 请合理使用技术，遵守学校/平台规则

### 💡 可能的应用场景

除了最初的设想，这套自动化框架还可以延伸到：
- 自动化测试（GUI 测试）
- 重复性桌面操作的批量处理

---

## ✨ 核心特性

- ✅ **窗口自动捕获**：智能识别并强制置顶爱思助手窗口（支持高 DPI 屏幕）
- ✅ **相对坐标录制**：基于窗口的相对坐标系统，支持窗口拖动
- ✅ **轨迹抖动模拟**：以用户自定义数值，为每次点击随机添加偏移，更近似真实运动轨迹
- ✅ **随机中点插入**：以自定义概率，随机在轨迹点间插入中点，更近似真实运动轨迹
- ✅ **灵活配置系统**：所有参数（循环次数、延迟、抖动范围等）均可通过配置文件调整
- ✅ **多路线管理**：支持录制和选择多条不同的运动轨迹
- ✅ **紧急停止机制**：全局 F12 热键随时中断程序

---

## 🛠️ 技术栈

- **语言**：Python 3.8+
- **核心库**：
  - `pygetwindow`：窗口查找与控制
  - `pynput`：鼠标/键盘监听与模拟
  - `pyautogui`：辅助点击操作
  - `ctypes`：Windows API 调用（DPI 适配 + 强制窗口激活）

---

## 📦 安装与运行

### 环境要求

- Windows 10/11（需要爱思助手）
- Python 3.8 或更高版本（开发者使用3.12）
- 一台用于打卡的iOS设备

### 1. 克隆项目

```bash
git clone https://github.com/Plant-Paramou/Smart_Sports_AutoLocate.git
cd Smart_Sports_AutoLocate
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 运行录制工具

```bash
python auto_location.py
```

### 4. 运行播放器

```bash
python route_player.py
```

---

## 📝 使用指南

### 第一步：录制路线

1. **启动爱思助手**，打开虚拟定位界面。确保页面全屏，把地图拉进到最大尺寸，首先将起点位置加入收藏。
2. 运行 `auto_location.py`
3. 输入路线名称（如 `campus_route_1`）
4. 程序会自动切换到爱思助手窗口
5. **重要！** 首先点击一次 **"修改虚拟定位"按钮**（程序会记录按钮位置）
6. 然后开始在地图上点击你的运动轨迹路径，每次定位点的间距尽可能小一点。
7. 重复以上步骤，以完整录制一圈，结束前，**务必确保**再次点击 **加入收藏的起点位置**
8. 完成后按 **F12** 结束录制
9. 路线会自动保存到 `routes/你的路线名.json`

### 第二步：配置参数

编辑 `config.json` 文件（首次运行会自动生成）：

```json
{
  "step_interval": 1.0,              // 已经移除
  "loop_count": 10,                  // 循环跑几圈
  "point_to_button_delay": 1.0,      // 点击轨迹点后等待多久再点按钮（秒）
  "button_to_enter_delay": 2.0,      // 点击按钮后等待多久再按 Enter（秒）
  "jitter_range": 3,                 // 坐标抖动范围（±像素）
  "midpoint_probability": 0.15       // 中点插入概率
}
```

**参数说明：**

| 参数 | 含义 | 推荐值 |
|------|------|--------|
| `loop_count` | 重复跑几圈 | 5-20 |
| `point_to_button_delay` | 点击轨迹点到点按钮的延迟 | 0.5-1.3 秒 |
| `button_to_enter_delay` | 点按钮到按 Enter 的延迟 | 1.7-2.5 秒 |
| `jitter_range` | 每次点击的随机偏移量 | 2-5 像素 |
| `midpoint_probability` | 在两点间插入中点的概率 | 0.1-0.2 (10%-20%) |

推荐自己多改几次 `point_to_button_delay` 和 `button_to_enter_delay` 的数值，以确定最优。

### 第三步：执行轨迹

1. 确保爱思助手已打开虚拟定位界面
2. 运行 `route_player.py`
3. 从列表中选择你录制的路线
4. 程序会自动：
   - 切换到爱思助手窗口
   - 按照录制的轨迹依次点击
   - 每次点击后自动点击"修改虚拟定位"按钮并按 Enter 确认
   - 重复执行配置文件中指定的圈数
5. 按 **F12** 可随时终止程序

---

## 🎨 核心算法解析

### 1. DPI 适配机制

Windows 高分屏下，屏幕缩放会导致坐标错位。本项目通过 `ctypes` 调用底层 API 设置 DPI 感知：

```python
ctypes.windll.shcore.SetProcessDpiAwareness(2)
```

### 2. 相对坐标系统

不使用屏幕绝对坐标，而是记录相对于窗口左上角的偏移：

```
录制时：相对坐标 = 鼠标绝对坐标 - 窗口左上角坐标
回放时：点击坐标 = 当前窗口左上角 + 录制的相对坐标
```

这样即使移动窗口，点击位置依然准确。

### 3. 强制窗口激活（核心技术）

Windows 有"防抢焦点"机制，普通方法无法将后台窗口置顶。本项目使用 **AttachThreadInput** 技术：

```python
# 获取前台窗口线程
foreground_thread_id = user32.GetWindowThreadProcessId(foreground_hwnd, None)
target_thread_id = user32.GetWindowThreadProcessId(hwnd, None)

# "伪装"成前台程序
user32.AttachThreadInput(foreground_thread_id, target_thread_id, True)
user32.SetForegroundWindow(hwnd)  # 此时可以成功置顶
user32.AttachThreadInput(foreground_thread_id, target_thread_id, False)  # 解除伪装
```

### 4. 抖动 + 中点插入算法

**抖动（Jitter）：**
```python
offset_x = random.randint(-jitter_range, jitter_range)
offset_y = random.randint(-jitter_range, jitter_range)
final_x = target_x + offset_x
final_y = target_y + offset_y
```

**中点插入：**
- 在两个轨迹点之间，按概率计算中点坐标并插入额外点击
- 跳过特殊位置（起点附近、终点附近），避免路径异常

---

## 📂 项目结构

```
Smart_Sports_AutoLocate/
│
├── auto_location.py          # 录制工具
├── route_player.py           # 播放器
├── config.json               # 配置文件（运行后自动生成）
├── requirements.txt          # 依赖列表
├── README.md                 # 本文档
│
└── routes/                   # 路线存储文件夹
    ├── route1.json
    ├── route2.json
    └── ...
```

---

## 🚧 已知限制

1. **仅支持 Windows 系统**（依赖 Win32 API）
2. **需要爱思助手**作为虚拟定位工具
3. **不能缩放/拖动地图**：录制完成后，回放前请勿改变地图视图。务必保证页面全屏，地图拉进最大尺寸。

---

## 🤝 贡献指南

欢迎任何形式的贡献！

1. Fork 本仓库
2. 创建你的特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交你的改动 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启一个 Pull Request

---

## 📄 开源协议

本项目采用 [MIT License](LICENSE) 开源协议。

---

## ⚖️ 免责声明

**本项目仅供学习交流使用，请勿用于任何违反校规、平台规则或法律法规的行为。**

- 使用本工具造成的任何后果（包括但不限于警告、处分等）由使用者自行承担
- 作者不对工具的任何使用方式负责
- 强烈建议：锻炼身体有助于健康，多去参加校园跑才是最好的选择！

---

<div align="center">

**⭐ 如果这个项目对你有帮助，请给个 Star！⭐**

Made with ❤️ by [卡利弗斯]

</div>
