import ctypes
import json
import os
import sys
import threading
import time
import tkinter as tk
from ctypes import wintypes
from tkinter import messagebox, ttk


if getattr(sys, "frozen", False):
    APP_DIR = os.path.dirname(sys.executable)
else:
    APP_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(APP_DIR, "phrases.json")
WINDOW_WIDTH = 1080
WINDOW_HEIGHT = 760

WM_HOTKEY = 0x0312
WM_QUIT = 0x0012
MOD_NOREPEAT = 0x4000
KEYEVENTF_KEYUP = 0x0002
VK_CONTROL = 0x11
VK_V = 0x56
GMEM_MOVEABLE = 0x0002
CF_UNICODETEXT = 13

VK = {
    "NUMPAD1": 0x61,
    "NUMPAD2": 0x62,
    "NUMPAD3": 0x63,
    "NUMPAD4": 0x64,
    "NUMPAD5": 0x65,
    "NUMPAD6": 0x66,
    "NUMPAD7": 0x67,
    "NUMPAD8": 0x68,
    "NUMPAD9": 0x69,
}

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)


class POINT(ctypes.Structure):
    _fields_ = [("x", wintypes.LONG), ("y", wintypes.LONG)]


class MSG(ctypes.Structure):
    _fields_ = [
        ("hwnd", wintypes.HWND),
        ("message", wintypes.UINT),
        ("wParam", wintypes.WPARAM),
        ("lParam", wintypes.LPARAM),
        ("time", wintypes.DWORD),
        ("pt", POINT),
    ]


user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
user32.RegisterHotKey.restype = wintypes.BOOL
user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
user32.UnregisterHotKey.restype = wintypes.BOOL
user32.GetMessageW.argtypes = [ctypes.POINTER(MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
user32.GetMessageW.restype = wintypes.BOOL
user32.PostThreadMessageW.argtypes = [wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.PostThreadMessageW.restype = wintypes.BOOL
user32.OpenClipboard.argtypes = [wintypes.HWND]
user32.OpenClipboard.restype = wintypes.BOOL
user32.CloseClipboard.restype = wintypes.BOOL
user32.EmptyClipboard.restype = wintypes.BOOL
user32.GetClipboardData.argtypes = [wintypes.UINT]
user32.GetClipboardData.restype = wintypes.HANDLE
user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
user32.SetClipboardData.restype = wintypes.HANDLE
user32.keybd_event.argtypes = [wintypes.BYTE, wintypes.BYTE, wintypes.DWORD, wintypes.ULONG]

kernel32.GetCurrentThreadId.restype = wintypes.DWORD
kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
kernel32.GlobalLock.restype = wintypes.LPVOID
kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
kernel32.GlobalUnlock.restype = wintypes.BOOL
kernel32.GlobalFree.argtypes = [wintypes.HGLOBAL]
kernel32.GlobalFree.restype = wintypes.HGLOBAL


def enable_dpi_awareness():
    try:
        shcore = ctypes.WinDLL("shcore")
        shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            user32.SetProcessDPIAware()
        except Exception:
            pass


def configure_tk_scaling(root):
    dpi = root.winfo_fpixels("1i")
    scale = max(1.0, dpi / 96)
    root.tk.call("tk", "scaling", scale)
    return scale


def default_config():
    return {
        "paste_delay_ms": 80,
        "restore_clipboard": True,
        "hotkeys": {
            "NUMPAD1": "上路小心，可能有人来抓。",
            "NUMPAD2": "我马上到，等我一下。",
            "NUMPAD3": "打野在附近，先别开。",
            "NUMPAD4": "可以打龙。",
            "NUMPAD5": "先发育，别急。",
            "NUMPAD6": "我没技能，等冷却。",
            "NUMPAD7": "推线后回家。",
            "NUMPAD8": "集合中路。",
            "NUMPAD9": "漂亮！",
        },
    }


def ensure_config():
    if not os.path.exists(CONFIG_FILE):
        save_config(default_config())


def load_config():
    ensure_config()
    with open(CONFIG_FILE, "r", encoding="utf-8") as file:
        loaded = json.load(file)

    config = default_config()
    config["paste_delay_ms"] = int(loaded.get("paste_delay_ms", config["paste_delay_ms"]))
    config["restore_clipboard"] = bool(loaded.get("restore_clipboard", config["restore_clipboard"]))
    loaded_hotkeys = loaded.get("hotkeys", {})
    for key in VK:
        config["hotkeys"][key] = str(loaded_hotkeys.get(key, config["hotkeys"][key]))
    return config


def save_config(config):
    normalized = default_config()
    normalized["paste_delay_ms"] = int(config.get("paste_delay_ms", 80))
    normalized["restore_clipboard"] = bool(config.get("restore_clipboard", True))
    hotkeys = config.get("hotkeys", {})
    for key in VK:
        normalized["hotkeys"][key] = str(hotkeys.get(key, ""))
    with open(CONFIG_FILE, "w", encoding="utf-8") as file:
        json.dump(normalized, file, ensure_ascii=False, indent=2)


def open_clipboard(retries=10):
    for _ in range(retries):
        if user32.OpenClipboard(None):
            return True
        time.sleep(0.03)
    return False


def get_clipboard_text():
    if not open_clipboard():
        return None
    try:
        handle = user32.GetClipboardData(CF_UNICODETEXT)
        if not handle:
            return None
        pointer = kernel32.GlobalLock(handle)
        if not pointer:
            return None
        try:
            return ctypes.wstring_at(pointer)
        finally:
            kernel32.GlobalUnlock(handle)
    finally:
        user32.CloseClipboard()


def set_clipboard_text(text):
    encoded = (text + "\0").encode("utf-16-le")
    handle = kernel32.GlobalAlloc(GMEM_MOVEABLE, len(encoded))
    if not handle:
        raise RuntimeError("无法分配剪贴板内存。")

    pointer = kernel32.GlobalLock(handle)
    if not pointer:
        kernel32.GlobalFree(handle)
        raise RuntimeError("无法锁定剪贴板内存。")
    ctypes.memmove(pointer, encoded, len(encoded))
    kernel32.GlobalUnlock(handle)

    if not open_clipboard():
        kernel32.GlobalFree(handle)
        raise RuntimeError("无法打开剪贴板。")
    try:
        user32.EmptyClipboard()
        if not user32.SetClipboardData(CF_UNICODETEXT, handle):
            raise RuntimeError("无法写入剪贴板。")
        handle = None
    finally:
        user32.CloseClipboard()
        if handle:
            kernel32.GlobalFree(handle)


def press_ctrl_v():
    user32.keybd_event(VK_CONTROL, 0, 0, 0)
    user32.keybd_event(VK_V, 0, 0, 0)
    user32.keybd_event(VK_V, 0, KEYEVENTF_KEYUP, 0)
    user32.keybd_event(VK_CONTROL, 0, KEYEVENTF_KEYUP, 0)


def paste_text(text, paste_delay_ms, restore_clipboard):
    previous_clipboard = get_clipboard_text() if restore_clipboard else None
    set_clipboard_text(text)
    time.sleep(max(int(paste_delay_ms), 0) / 1000)
    press_ctrl_v()
    if restore_clipboard and previous_clipboard is not None:
        time.sleep(0.25)
        set_clipboard_text(previous_clipboard)


class HotkeyManager:
    def __init__(self):
        self._lock = threading.RLock()
        self._thread = None
        self._thread_id = None
        self._running = False
        self._last_error = ""

    def status(self):
        with self._lock:
            return {"running": self._running, "last_error": self._last_error}

    def start(self):
        with self._lock:
            if self._running:
                return self.status()
            self._last_error = ""
            config = load_config()
            self._thread = threading.Thread(target=self._run, args=(config,), daemon=True)
            self._thread.start()

        for _ in range(30):
            time.sleep(0.05)
            with self._lock:
                if self._running or self._last_error:
                    break
        return self.status()

    def stop(self):
        with self._lock:
            thread = self._thread
            thread_id = self._thread_id
        if thread and thread_id:
            user32.PostThreadMessageW(thread_id, WM_QUIT, 0, 0)
            thread.join(timeout=2)
        with self._lock:
            self._running = False
            self._thread = None
            self._thread_id = None
        return self.status()

    def restart(self):
        self.stop()
        return self.start()

    def _run(self, config):
        registered = []
        try:
            thread_id = kernel32.GetCurrentThreadId()
            with self._lock:
                self._thread_id = thread_id

            for index, key in enumerate(VK, start=1):
                if user32.RegisterHotKey(None, index, MOD_NOREPEAT, VK[key]):
                    registered.append(index)
                else:
                    error = ctypes.get_last_error()
                    raise RuntimeError(f"{key} 注册失败，可能被游戏、输入法或其他软件占用。错误码：{error}")

            with self._lock:
                self._running = True

            msg = MSG()
            while True:
                result = user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
                if result == 0:
                    break
                if result == -1:
                    raise RuntimeError("读取 Windows 热键消息失败。")
                if msg.message == WM_HOTKEY:
                    hotkey_name = f"NUMPAD{int(msg.wParam)}"
                    text = config["hotkeys"].get(hotkey_name, "")
                    if text:
                        paste_text(text, config["paste_delay_ms"], config["restore_clipboard"])
        except Exception as exc:
            with self._lock:
                self._last_error = str(exc)
        finally:
            for hotkey_id in registered:
                user32.UnregisterHotKey(None, hotkey_id)
            with self._lock:
                self._running = False
                self._thread = None
                self._thread_id = None


class QuickChatApp:
    def __init__(self, root):
        self.root = root
        self.manager = HotkeyManager()
        self.text_boxes = {}
        self.status_var = tk.StringVar(value="未启动")
        self.message_var = tk.StringVar(value="保存后启动热键，把光标放进聊天框即可使用。")
        self.ui_scale = configure_tk_scaling(self.root)
        self.font_family = "Microsoft YaHei UI"

        self.root.title("小键盘快捷聊天")
        self.root.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")
        self.root.minsize(920, 660)
        self.root.configure(bg="#eef2f7")
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.build_ui()
        self.load_values()
        self.refresh_status()

    def build_ui(self):
        title_font = (self.font_family, 24, "bold")
        body_font = (self.font_family, 12)
        card_title_font = (self.font_family, 12, "bold")
        badge_font = ("Segoe UI", 10, "bold")
        button_font = (self.font_family, 11, "bold")
        input_font = (self.font_family, 12)
        status_font = (self.font_family, 11, "bold")

        self.colors = {
            "bg": "#eef2f7",
            "surface": "#ffffff",
            "surface_soft": "#f8fafc",
            "border": "#d7dee9",
            "text": "#172033",
            "muted": "#64748b",
            "primary": "#2563eb",
            "primary_hover": "#1d4ed8",
            "danger": "#dc2626",
            "danger_hover": "#b91c1c",
            "success": "#15803d",
            "success_bg": "#dcfce7",
            "neutral_bg": "#e2e8f0",
        }

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Root.TFrame", background=self.colors["bg"])
        style.configure("Surface.TFrame", background=self.colors["surface"])
        style.configure("Soft.TFrame", background=self.colors["surface_soft"])
        style.configure("Title.TLabel", background=self.colors["surface"], foreground=self.colors["text"], font=title_font)
        style.configure("Body.TLabel", background=self.colors["surface"], foreground=self.colors["muted"], font=body_font)
        style.configure("CardTitle.TLabel", background=self.colors["surface"], foreground=self.colors["text"], font=card_title_font)
        style.configure("KeyBadge.TLabel", background="#e0ecff", foreground=self.colors["primary"], font=badge_font, padding=(8, 3))
        style.configure("Message.TLabel", background=self.colors["bg"], foreground=self.colors["muted"], font=body_font)
        style.configure("Primary.TButton", background=self.colors["primary"], foreground="#ffffff", borderwidth=0, focusthickness=0, font=button_font, padding=(20, 11))
        style.configure("Secondary.TButton", background="#334155", foreground="#ffffff", borderwidth=0, focusthickness=0, font=button_font, padding=(20, 11))
        style.configure("Danger.TButton", background=self.colors["danger"], foreground="#ffffff", borderwidth=0, focusthickness=0, font=button_font, padding=(20, 11))
        style.map("Primary.TButton", background=[("active", self.colors["primary_hover"]), ("disabled", "#94a3b8")])
        style.map("Secondary.TButton", background=[("active", "#1e293b"), ("disabled", "#94a3b8")])
        style.map("Danger.TButton", background=[("active", self.colors["danger_hover"]), ("disabled", "#fca5a5")])

        shell = ttk.Frame(self.root, style="Root.TFrame", padding=(24, 22, 24, 18))
        shell.pack(fill="both", expand=True)
        shell.columnconfigure(0, weight=1)
        shell.rowconfigure(1, weight=1)

        top = ttk.Frame(shell, style="Surface.TFrame", padding=(22, 18))
        top.grid(row=0, column=0, sticky="ew", pady=(0, 16))
        top.columnconfigure(0, weight=1)

        title_block = ttk.Frame(top, style="Surface.TFrame")
        title_block.grid(row=0, column=0, sticky="ew")
        title_block.columnconfigure(0, weight=1)
        ttk.Label(title_block, text="小键盘快捷聊天", style="Title.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(
            title_block,
            text="编辑 9 条常用话术，启动后在任意聊天框按小键盘 1-9 快速输入。",
            style="Body.TLabel",
        ).grid(row=1, column=0, sticky="w", pady=(5, 0))

        self.status_label = tk.Label(
            title_block,
            textvariable=self.status_var,
            bg=self.colors["neutral_bg"],
            fg=self.colors["muted"],
            font=status_font,
            padx=16,
            pady=7,
            relief="flat",
        )
        self.status_label.grid(row=0, column=1, rowspan=2, sticky="e", padx=(18, 0))

        toolbar = ttk.Frame(top, style="Surface.TFrame")
        toolbar.grid(row=1, column=0, sticky="ew", pady=(18, 0))
        self.start_button = ttk.Button(toolbar, text="启动", command=self.start_hotkeys, style="Primary.TButton")
        self.stop_button = ttk.Button(toolbar, text="停止", command=self.stop_hotkeys, style="Danger.TButton")
        self.save_button = ttk.Button(toolbar, text="保存", command=self.save_values, style="Secondary.TButton")
        self.start_button.pack(side="left", padx=(0, 10))
        self.stop_button.pack(side="left", padx=(0, 10))
        self.save_button.pack(side="left")

        grid = ttk.Frame(shell, style="Root.TFrame")
        grid.grid(row=1, column=0, sticky="nsew")
        for row in range(3):
            grid.rowconfigure(row, weight=1, uniform="row")
        for column in range(3):
            grid.columnconfigure(column, weight=1, uniform="column")

        for index, key in enumerate(VK, start=1):
            cell = tk.Frame(
                grid,
                bg=self.colors["surface"],
                highlightbackground=self.colors["border"],
                highlightthickness=1,
                bd=0,
            )
            cell.grid(row=(index - 1) // 3, column=(index - 1) % 3, sticky="nsew", padx=7, pady=7)
            cell.rowconfigure(1, weight=1)
            cell.columnconfigure(0, weight=1)

            head = ttk.Frame(cell, style="Surface.TFrame", padding=(12, 10, 12, 4))
            head.grid(row=0, column=0, sticky="ew")
            head.columnconfigure(0, weight=1)
            ttk.Label(head, text=f"小键盘 {index}", style="CardTitle.TLabel").grid(row=0, column=0, sticky="w")
            ttk.Label(head, text=key, style="KeyBadge.TLabel").grid(row=0, column=1, sticky="e")

            text = tk.Text(
                cell,
                height=4,
                wrap="word",
                undo=True,
                font=input_font,
                relief="flat",
                borderwidth=0,
                padx=12,
                pady=10,
                bg=self.colors["surface_soft"],
                fg=self.colors["text"],
                insertbackground=self.colors["primary"],
                selectbackground="#bfdbfe",
                selectforeground=self.colors["text"],
            )
            text.grid(row=1, column=0, sticky="nsew", padx=12, pady=(6, 12))
            self.text_boxes[key] = text

        message_bar = tk.Frame(shell, bg=self.colors["bg"])
        message_bar.grid(row=2, column=0, sticky="ew", pady=(12, 0))
        self.message_label = tk.Label(
            message_bar,
            textvariable=self.message_var,
            bg=self.colors["bg"],
            fg=self.colors["muted"],
            font=body_font,
            anchor="w",
            justify="left",
        )
        self.message_label.pack(fill="x")

    def load_values(self):
        config = load_config()
        for key, text_box in self.text_boxes.items():
            text_box.delete("1.0", "end")
            text_box.insert("1.0", config["hotkeys"].get(key, ""))

    def collect_config(self):
        config = load_config()
        for key, text_box in self.text_boxes.items():
            config["hotkeys"][key] = text_box.get("1.0", "end-1c")
        return config

    def save_values(self):
        save_config(self.collect_config())
        if self.manager.status()["running"]:
            status = self.manager.restart()
            self.apply_status(status)
            if status["running"]:
                self.message_var.set("已保存，并重新加载了正在运行的快捷键。")
        else:
            self.message_var.set("已保存。")

    def start_hotkeys(self):
        save_config(self.collect_config())
        status = self.manager.start()
        self.apply_status(status)
        if status["running"]:
            self.message_var.set("已启动。把光标放进聊天框后，按小键盘 1-9。")
        elif status["last_error"]:
            messagebox.showerror("启动失败", status["last_error"])

    def stop_hotkeys(self):
        status = self.manager.stop()
        self.apply_status(status)
        self.message_var.set("已停止。")

    def refresh_status(self):
        self.apply_status(self.manager.status())
        self.root.after(500, self.refresh_status)

    def apply_status(self, status):
        if status["running"]:
            self.status_var.set("运行中")
            self.status_label.configure(bg=self.colors["success_bg"], fg=self.colors["success"])
            self.start_button.configure(state="disabled")
            self.stop_button.configure(state="normal")
        else:
            self.status_var.set("未启动")
            self.status_label.configure(bg=self.colors["neutral_bg"], fg=self.colors["muted"])
            self.start_button.configure(state="normal")
            self.stop_button.configure(state="disabled")
        if status["last_error"]:
            self.message_var.set(status["last_error"])

    def on_close(self):
        self.manager.stop()
        self.root.destroy()


def main():
    if os.name != "nt":
        raise SystemExit("此工具只支持 Windows。")

    ensure_config()
    enable_dpi_awareness()
    root = tk.Tk()
    QuickChatApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
