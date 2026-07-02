# 🔔 CC 悬浮窗通知插件

> 让 Claude Code 的权限确认和任务完成通知，以**桌面悬浮窗**的形式出现在屏幕右下角。

[![Windows](https://img.shields.io/badge/platform-Windows-0078D6?logo=windows)](https://github.com/Milletsoo/cc-float-notify)
[![Python](https://img.shields.io/badge/python-%3E%3D3.10-blue?logo=python)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)

---

## 🎯 这是什么？

我是一个**不会写代码的小白用户**，经常遇到这样的困扰：

- 🙈 CC 弹权限确认时，我正在做别的事，切过去很麻烦
- 😴 CC 回答完一轮停在那里，我完全不知道它已经好了
- 🤔 每次确认都是英文或技术术语，看不懂到底要我确认什么

这个插件解决了这三个问题：**弹窗自动置顶 → 大白话中文 → 一键回应 → 不用切窗口**。

---

## 📸 效果预览

### 权限确认弹窗

```
┌──────────────────────────────────────┐
│ 🔔  Claude Code  需要你的确认      ✕ │
├──────────────────────────────────────┤
│ CC 正要运行以下 PowerShell 命令：     │
│                                      │
│ 用途：创建一个测试文件夹              │
│ 命令：New-Item -ItemType Directory... │
│                                      │
│ 此命令需要你确认，因为它会：          │
│   在你的电脑上执行 PowerShell 命令    │
├──────────────────────────────────────┤
│    [✅ 允许]  [❌ 拒绝]  [📌 跳转]   │
└──────────────────────────────────────┘
```

### 任务完成通知

```
┌──────────────────────────────────────┐
│ ✅  Claude Code  任务已完成        ✕ │
├──────────────────────────────────────┤
│ CC 已完成当前任务                    │
│ 点击「跳转查看」切到 CC 窗口看结果。  │
├──────────────────────────────────────┤
│      [📌 跳转查看]   [✕  关  闭]     │
└──────────────────────────────────────┘
```

---

## 📦 安装（30 秒）

### 前提
- Windows 10/11
- Python 3.10+（已自带 tkinter）

### 方法一：作为 CC 插件安装（推荐）

```bash
# 1. 添加插件市场
/plugin marketplace add Milletsoo/cc-float-notify

# 2. 安装插件
/plugin install cc-float-notify@Milletsoo/cc-float-notify
```

### 方法二：手动安装

```bash
# 1. 复制脚本
cp scripts/cc-float-notify.py ~/.claude/cc-float-notify.py

# 2. 在 ~/.claude/settings.json 中添加 hooks：
```

```json
{
  "hooks": {
    "PermissionRequest": [{
      "matcher": ".*",
      "hooks": [{
        "type": "command",
        "command": "python 你的路径/.claude/cc-float-notify.py"
      }]
    }],
    "Stop": [{
      "matcher": "",
      "hooks": [{
        "type": "command",
        "command": "python 你的路径/.claude/cc-float-notify.py --mode notify"
      }]
    }]
  }
}
```

---

## 🎮 交互方式

| 按钮 | 效果 |
|------|------|
| **✅ 允许** | CC 收到许可，继续执行 |
| **❌ 拒绝** | CC 收到拒绝，取消操作 |
| **📌 跳转** | 切到 CC 窗口（弹窗暂隐 3 秒后恢复） |
| **✕ 关闭** | 关闭弹窗，CC 退回终端询问（不做决定） |

- 鼠标移入变清晰，移出变半透明
- 可拖拽移动位置
- 5 分钟无操作自动拒绝（确认模式）/ 3 分钟自动关闭（通知模式）

---

## 🏗 怎么做的

```
CC Hook 触发（权限/完成）
    ↓
运行 Python 脚本 → 读取 Hook 传来的 JSON
    ↓
翻译成大白话中文
    ↓
tkinter 创建置顶悬浮窗（topmost, overrideredirect）
    ↓
用户点击按钮 → 决策写入 stdout → CC 读取
    ↓
悬浮窗消失
```

**技术栈：**
- `Python 3.11` + `tkinter`（零额外依赖）
- CC `PermissionRequest` Hook + `Stop` Hook
- Win32 API（`EnumWindows` + `SetForegroundWindow`）实现窗口跳转
- Canvas 绘制圆角卡片 UI

---

## 📂 文件结构

```
cc-float-notify/
├── .claude-plugin/
│   └── plugin.json          # 插件元数据
├── hooks/
│   └── hooks.json           # Hook 配置模板
├── scripts/
│   └── cc-float-notify.py   # 核心脚本（~280 行）
├── README.md                # 本文件
└── .gitignore
```

---

## 🐛 已知限制

- 仅支持 **Windows**（tkinter 在其他平台工作但窗口跳转功能依赖 Win32 API）
- 需要 **Python 已安装并加入 PATH**（或手动指定完整路径）
- CC 传来的 JSON 中 Windows 路径可能含未转义反斜杠，脚本已内置修复

---

## 📝 License

MIT © [Milletsoo](https://github.com/Milletsoo)

---

> 如果你是 CC 用户：装了它，你的 CC 会主动找你，不用你一直盯着了。
> 如果你是开发者：随便 fork、提 PR、拿去改。
