#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CC 悬浮窗插件 v4
两种模式：
  - 默认（确认模式）：权限请求弹窗，三按钮（允许/拒绝/跳转）
  - --mode notify（通知模式）：任务完成通知，两按钮（跳转/关闭）
✕ = 关闭弹窗，不做任何决策
"""

import sys, json, os, re, ctypes, subprocess
from ctypes import wintypes

# ═══════════════════════════════════════════════════════
#  大白话中文
# ═══════════════════════════════════════════════════════
TOOL_CN = {
    "Bash": "运行终端命令", "Edit": "修改文件", "Write": "写入文件",
    "WebSearch": "联网搜索", "WebFetch": "访问网页", "PowerShell": "运行命令",
    "AskUserQuestion": "弹窗提问", "Agent": "启动子智能体",
    "Read": "读取文件", "CronCreate": "创建定时任务",
}

def explain_what(tool_name, tool_input):
    if not isinstance(tool_input, dict):
        tool_input = {}
    desc = tool_input.get("description", "").strip()
    if tool_name in ("Bash", "PowerShell"):
        cmd = tool_input.get("command", "")
        parts = []
        if desc: parts.append(f"用途：{desc}")
        if cmd: parts.append(f"命令：{cmd[:120]}")
        return "\n".join(parts) if parts else "CC 要在你电脑上运行命令"
    elif tool_name == "Edit":
        fp = tool_input.get("file_path", ""); parts = []
        if desc: parts.append(f"用途：{desc}")
        if fp: parts.append(f"文件：{fp}")
        return "\n".join(parts) if parts else "CC 要修改文件内容"
    elif tool_name == "Write":
        fp = tool_input.get("file_path", ""); parts = []
        if desc: parts.append(f"用途：{desc}")
        if fp: parts.append(f"文件：{fp}")
        return "\n".join(parts) if parts else "CC 要创建或覆盖文件"
    elif tool_name == "WebSearch":
        q = tool_input.get("query", ""); return f"搜索：{q[:120]}" if q else "CC 要联网搜索"
    elif tool_name == "WebFetch":
        u = tool_input.get("url", ""); return f"网址：{u[:150]}" if u else "CC 要访问网页"
    elif tool_name == "AskUserQuestion": return "CC 有问题需要你选择和确认"
    elif tool_name == "Agent":
        return f"任务：{desc[:150]}" if desc else "CC 要启动一个子任务"
    return desc if desc else "CC 需要你确认这个操作"


# ═══════════════════════════════════════════════════════
#  JSON 解析
# ═══════════════════════════════════════════════════════
def fix_json(raw):
    result, i, in_string = [], 0, False
    while i < len(raw):
        ch = raw[i]
        if ch == '"' and (i == 0 or raw[i-1] != '\\'):
            in_string = not in_string; result.append(ch)
        elif ch == '\\' and in_string:
            if i + 1 < len(raw):
                if raw[i+1] in '"\\/bfnrtu': result.append(ch)
                else: result.append('\\\\')
            else: result.append('\\\\')
        else: result.append(ch)
        i += 1
    return ''.join(result)

def read_input():
    try:
        raw_bytes = sys.stdin.buffer.read()
        raw = raw_bytes.decode('utf-8')
    except Exception:
        raw = sys.stdin.read()
    if not raw.strip(): return None
    try: return json.loads(raw)
    except json.JSONDecodeError: pass
    fixed = fix_json(raw)
    try: return json.loads(fixed)
    except json.JSONDecodeError: pass
    m = re.search(r'"tool_name"\s*:\s*"([^"]*)"', raw)
    tool_name = m.group(1) if m else ""
    m = re.search(r'"command"\s*:\s*"((?:[^"\\]|\\.)*)"', raw)
    cmd = m.group(1) if m else ""
    m = re.search(r'"description"\s*:\s*"((?:[^"\\]|\\.)*)"', raw)
    desc = m.group(1) if m else ""
    m = re.search(r'"file_path"\s*:\s*"((?:[^"\\]|\\.)*)"', raw)
    fp = m.group(1) if m else ""
    m = re.search(r'"query"\s*:\s*"((?:[^"\\]|\\.)*)"', raw)
    query = m.group(1) if m else ""
    m = re.search(r'"url"\s*:\s*"((?:[^"\\]|\\.)*)"', raw)
    url = m.group(1) if m else ""
    ti = {}
    if cmd: ti["command"] = cmd
    if fp: ti["file_path"] = fp
    if desc: ti["description"] = desc
    if query: ti["query"] = query
    if url: ti["url"] = url
    return {"tool_name": tool_name, "tool_input": ti} if tool_name else None


# ═══════════════════════════════════════════════════════
#  Windows 窗口激活
# ═══════════════════════════════════════════════════════
user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
_found_windows = []
_ENUM_CB = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

def _enum_proc(hwnd, lParam):
    n = user32.GetWindowTextLengthW(hwnd)
    if n == 0: return True
    buf = ctypes.create_unicode_buffer(n + 1)
    user32.GetWindowTextW(hwnd, buf, n + 1)
    t = buf.value
    for kw in ("Claude Code", "Visual Studio Code", "Cursor", "claude", "CC提醒"):
        if kw.lower() in t.lower():
            _found_windows.append((hwnd, t)); break
    return True

def activate_cc():
    global _found_windows
    _found_windows = []
    try:
        user32.EnumWindows(_ENUM_CB(_enum_proc), 0)
        if not _found_windows: return False
        hwnd = _found_windows[0][0]
        SW_RESTORE = 9
        if user32.IsIconic(hwnd): user32.ShowWindow(hwnd, SW_RESTORE)
        cur = kernel32.GetCurrentThreadId()
        tgt = user32.GetWindowThreadProcessId(hwnd, None)
        if cur != tgt:
            user32.AttachThreadInput(cur, tgt, True)
            user32.SetForegroundWindow(hwnd)
            user32.AttachThreadInput(cur, tgt, False)
        else: user32.SetForegroundWindow(hwnd)
        return True
    except Exception:
        try:
            subprocess.run(["powershell", "-NoProfile", "-Command",
                r"(New-Object -ComObject WScript.Shell).AppActivate((Get-Process code -ErrorAction SilentlyContinue | Where-Object {$_.MainWindowTitle -ne ''} | Select-Object -First 1).Id)"],
                capture_output=True, timeout=5)
        except Exception: pass
        return False


# ═══════════════════════════════════════════════════════
#  GUI 核心
# ═══════════════════════════════════════════════════════
def show_notification(info, mode="confirm"):
    """
    mode = "confirm" : 三按钮（允许/拒绝/跳转），用于权限确认
    mode = "notify"  : 两按钮（跳转/关闭），用于任务完成通知
    """
    import tkinter as tk

    result = {"decision": None}
    root = tk.Tk()
    root.resizable(False, False)
    root.overrideredirect(True)
    root.attributes("-topmost", True)

    # 颜色
    BG="#1e1e2e"; CARD="#262636"; TITLE_BG="#313244"; FG="#cdd6f4"
    FG_DIM="#a6adc8"; ACCENT="#cba6f7"; GREEN="#40a02b"; RED="#d20f39"
    BLUE="#1e66f5"; YELLOW="#f9e2af"

    WIDTH=380; PAD_LR=20; TXT_W=WIDTH-PAD_LR*2; RADIUS=16; TITLE_H=34

    # ── 计算高度 ──
    dummy = tk.Label(root, font=("Microsoft YaHei UI", 10), wraplength=TXT_W)
    total_txt_h = 0
    action_title = info.get("action_title", "")
    if action_title:
        dummy.config(text=action_title, font=("Microsoft YaHei UI", 11, "bold"))
        total_txt_h += dummy.winfo_reqheight() + 6
    explanation = info.get("explanation", "")
    if explanation:
        for line in explanation.split("\n"):
            if line.strip():
                dummy.config(text=line, font=("Microsoft YaHei UI", 10))
                total_txt_h += dummy.winfo_reqheight() + 2
    tip = info.get("tip", "")
    if tip:
        dummy.config(text="此命令需要你确认，因为它会：", font=("Microsoft YaHei UI", 9))
        total_txt_h += dummy.winfo_reqheight() + 6
        dummy.config(text=tip, font=("Microsoft YaHei UI", 9))
        total_txt_h += dummy.winfo_reqheight() + 4
    dummy.destroy()

    BTN_H=32; content_h=max(total_txt_h, 80)
    HEIGHT=TITLE_H+14+content_h+24+BTN_H+30
    HEIGHT=max(HEIGHT, 200)

    screen_w=root.winfo_screenwidth(); screen_h=root.winfo_screenheight()
    x=screen_w-WIDTH-16; y=screen_h-HEIGHT-60
    root.geometry(f"{WIDTH}x{HEIGHT}+{x}+{y}")

    root.attributes("-transparentcolor", "black")
    root.configure(bg="black")

    canvas = tk.Canvas(root, bg="black", highlightthickness=0, width=WIDTH, height=HEIGHT)
    canvas.pack()

    def rrect(c, x1, y1, x2, y2, r, **kw):
        return c.create_polygon(
            x1+r,y1, x2-r,y1, x2,y1, x2,y1+r, x2,y2-r, x2,y2, x2-r,y2,
            x1+r,y2, x1,y2, x1,y2-r, x1,y1+r, x1,y1, smooth=True, **kw)

    rrect(canvas, 4, 4, WIDTH-4, HEIGHT-4, RADIUS, fill="#111122", outline="")
    rrect(canvas, 0, 0, WIDTH, HEIGHT-4, RADIUS, fill=CARD, outline="#45475a", width=1)

    # 标题栏
    rrect(canvas, 0, 0, WIDTH, TITLE_H+RADIUS//2, RADIUS, fill=TITLE_BG, outline="")
    canvas.create_rectangle(0, TITLE_H, WIDTH, TITLE_H+RADIUS, fill=TITLE_BG, outline="", tags="tr")

    title_text = {
        "confirm": "🔔  Claude Code  需要你的确认",
        "notify":  "✅  Claude Code  任务已完成",
    }[mode]

    canvas.create_text(PAD_LR, TITLE_H//2, text=title_text,
                       fill=ACCENT, anchor="w",
                       font=("Microsoft YaHei UI", 10, "bold"), tags="ttl")

    # ✕ 按钮 — 统一定义：关闭/无操作
    def do_dismiss():
        """关闭弹窗，不做任何决策"""
        result["decision"] = None
        root.quit()

    canvas.create_text(WIDTH-18, TITLE_H//2, text="✕", fill="#6c7086",
                       font=("Segoe UI", 14), anchor="center", tags="cls")
    canvas.tag_bind("cls", "<Button-1>", lambda e: do_dismiss())
    canvas.tag_bind("cls", "<Enter>", lambda e: canvas.itemconfig("cls", fill="#f38ba8"))
    canvas.tag_bind("cls", "<Leave>", lambda e: canvas.itemconfig("cls", fill="#6c7086"))

    # 拖拽
    def sm(e): root._dx,root._dy = e.x,e.y
    def dm(e): root.geometry(f"+{root.winfo_x()+e.x-root._dx}+{root.winfo_y()+e.y-root._dy}")
    for t in ("ttl","tr"): canvas.tag_bind(t,"<Button-1>",sm); canvas.tag_bind(t,"<B1-Motion>",dm)

    # ── 内容 ──
    cy = TITLE_H + 14

    if action_title:
        tid = canvas.create_text(PAD_LR, cy, text=action_title, fill=FG,
                                  anchor="nw", width=TXT_W,
                                  font=("Microsoft YaHei UI", 11, "bold"))
        bbox = canvas.bbox(tid); cy = bbox[3]+8 if bbox else cy+26

    if explanation:
        tid = canvas.create_text(PAD_LR, cy, text=explanation, fill=FG_DIM,
                                  anchor="nw", width=TXT_W,
                                  font=("Microsoft YaHei UI", 10))
        bbox = canvas.bbox(tid); cy = bbox[3]+8 if bbox else cy+40

    if tip and mode == "confirm":
        cy += 2
        tid = canvas.create_text(PAD_LR, cy, text="此命令需要你确认，因为它会：",
                                  fill=YELLOW, anchor="nw", width=TXT_W,
                                  font=("Microsoft YaHei UI", 9))
        bbox = canvas.bbox(tid); cy = bbox[3]+4 if bbox else cy+16
        tid = canvas.create_text(PAD_LR, cy, text=tip, fill=YELLOW,
                                  anchor="nw", width=TXT_W,
                                  font=("Microsoft YaHei UI", 9))
        bbox = canvas.bbox(tid); cy = bbox[3]+4 if bbox else cy+18

    # 高度重算
    btn_area_y = cy + 16
    needed_h = btn_area_y + BTN_H + 20
    if needed_h > HEIGHT:
        HEIGHT = needed_h
        root.geometry(f"{WIDTH}x{HEIGHT}+{x}+{y}")
        canvas.config(height=HEIGHT)
        rrect(canvas, 4, 4, WIDTH-4, HEIGHT-4, RADIUS, fill="#111122", outline="", tags="cs")
        rrect(canvas, 0, 0, WIDTH, HEIGHT-4, RADIUS, fill=CARD, outline="#45475a", width=1, tags="cb")

    # ── 按钮 ──
    if mode == "confirm":
        # 三个按钮：允许 / 拒绝 / 跳转
        BTN_W=106; GAP=10
        TOTAL=BTN_W*3+GAP*2; bx=(WIDTH-TOTAL)//2; by=HEIGHT-BTN_H-12
    else:
        # 两个按钮：跳转 / 关闭
        BTN_W=140; GAP=16
        TOTAL=BTN_W*2+GAP; bx=(WIDTH-TOTAL)//2; by=HEIGHT-BTN_H-12

    def pill(c, x, y, w, h, text, color, cmd, tag):
        r=h//2; x1,y1=x-w//2,y-h//2; x2,y2=x+w//2,y+h//2
        bg=rrect(c,x1,y1,x2,y2,r,fill=color,outline="",tags=tag+"bg")
        tx=c.create_text(x,y+1,text=text,fill="white",
                         font=("Microsoft YaHei UI",10,"bold"),
                         anchor="center",tags=tag+"tx")
        c.tag_bind(tag+"bg","<Button-1>",lambda e: cmd())
        c.tag_bind(tag+"tx","<Button-1>",lambda e: cmd())
        return tag+"bg"

    def finish(decision):
        result["decision"] = decision
        root.quit()

    def do_allow(): finish("allow")
    def do_deny():  finish("deny")

    def do_jump():
        root.withdraw()
        activate_cc()
        root.after(3000, lambda: root.deiconify() if result["decision"] is None else None)

    if mode == "confirm":
        pill(canvas, bx+BTN_W//2,                         by+BTN_H//2, BTN_W,BTN_H,"✅ 允许",GREEN,do_allow,"a")
        pill(canvas, bx+BTN_W+GAP+BTN_W//2,               by+BTN_H//2, BTN_W,BTN_H,"❌ 拒绝",RED,  do_deny, "d")
        pill(canvas, bx+BTN_W*2+GAP*2+BTN_W//2,           by+BTN_H//2, BTN_W,BTN_H,"📌 跳转",BLUE, do_jump, "j")
        canvas.tag_bind("a"+"bg","<Enter>",lambda e: canvas.itemconfig("a"+"bg",fill="#2d7a1b"))
        canvas.tag_bind("d"+"bg","<Enter>",lambda e: canvas.itemconfig("d"+"bg",fill="#b01030"))
        canvas.tag_bind("j"+"bg","<Enter>",lambda e: canvas.itemconfig("j"+"bg",fill="#1555d0"))
        # 超时自动拒绝
        root.after(5*60*1000, lambda: finish("deny"))
    else:
        # notify 模式：只有跳转和关闭
        pill(canvas, bx+BTN_W//2,           by+BTN_H//2, BTN_W,BTN_H,"📌 跳转查看",BLUE, do_jump, "j")
        pill(canvas, bx+BTN_W+GAP+BTN_W//2, by+BTN_H//2, BTN_W,BTN_H,"✕  关  闭",  RED,  do_dismiss,"d")
        canvas.tag_bind("j"+"bg","<Enter>",lambda e: canvas.itemconfig("j"+"bg",fill="#1555d0"))
        canvas.tag_bind("d"+"bg","<Enter>",lambda e: canvas.itemconfig("d"+"bg",fill="#b01030"))
        # 3 分钟超时自动关闭
        root.after(3*60*1000, lambda: do_dismiss())

    # 透明度
    canvas.bind("<Enter>",lambda e: root.attributes("-alpha",1.0))
    canvas.bind("<Leave>",lambda e: root.attributes("-alpha",0.93))
    root.attributes("-alpha", 0.94)

    root.mainloop()
    try: root.destroy()
    except Exception: pass
    return result["decision"]


# ═══════════════════════════════════════════════════════
#  main
# ═══════════════════════════════════════════════════════
def main():
    mode = "confirm"
    if "--mode" in sys.argv:
        idx = sys.argv.index("--mode")
        if idx + 1 < len(sys.argv):
            mode = sys.argv[idx + 1]

    if mode == "notify":
        # 任务完成通知：固定内容
        info = {
            "action_title": "CC 已完成当前任务",
            "explanation": "Claude Code 已完成这一轮的思考和生成。\n点击「跳转查看」切到 CC 窗口查看结果。",
            "tip": "",
        }
        decision = None
        try: decision = show_notification(info, mode="notify")
        except Exception: pass
        # 通知模式不需要输出决策
        sys.exit(0)

    else:
        # 确认模式：解析 CC 传来的操作信息
        data = read_input()
        tool_name = (data or {}).get("tool_name", "")
        tool_input = (data or {}).get("tool_input", {})
        if not isinstance(tool_input, dict): tool_input = {}

        tool_cn = TOOL_CN.get(tool_name, tool_name or "需要确认的操作")
        title_map = {
            "Bash": "CC 正要运行以下终端命令：",
            "PowerShell": "CC 正要运行以下 PowerShell 命令：",
            "Edit": "CC 正要修改以下文件：",
            "Write": "CC 正要写入以下文件：",
            "WebSearch": "CC 正要联网搜索：",
            "WebFetch": "CC 正要访问以下网页：",
            "AskUserQuestion": "CC 有以下问题需要你确认：",
            "Agent": "CC 正要启动一个子任务：",
        }
        action_title = title_map.get(tool_name, f"CC 正要执行以下操作（{tool_cn}）：")
        explanation = explain_what(tool_name, tool_input)
        tip_map = {
            "Bash":"此命令会在你电脑上执行 Shell 命令",
            "PowerShell":"此命令会在你电脑上执行 PowerShell 命令",
            "Edit":"此操作会修改文件内容",
            "Write":"此操作会创建或覆盖文件",
            "WebSearch":"此操作会联网搜索信息",
            "WebFetch":"此操作会访问外部网页",
        }
        tip = tip_map.get(tool_name, "")

        info = {"action_title":action_title,"explanation":explanation,"tip":tip,"tool_cn":tool_cn}

        try: decision = show_notification(info, mode="confirm")
        except Exception: decision = None

        # ✕ = 不输出决策 → CC 回退到终端询问
        if decision == "allow":
            print(json.dumps({"hookSpecificOutput":{"hookEventName":"PermissionRequest","decision":{"behavior":"allow"}}},ensure_ascii=False))
            sys.stdout.flush(); os._exit(0)
        elif decision == "deny":
            print(json.dumps({"hookSpecificOutput":{"hookEventName":"PermissionRequest","decision":{"behavior":"deny"}}},ensure_ascii=False))
            sys.stdout.flush(); os._exit(2)
        else:
            # decision is None → 不输出任何决策 → CC 退回终端
            sys.exit(0)


if __name__ == "__main__":
    main()
