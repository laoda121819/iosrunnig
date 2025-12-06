import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox
from tkinter import scrolledtext
from pathlib import Path

import tools.run as runner
import tools.parseRoute as parseRoute
import tools.utils as utils
from tools.initialize import connect as device_connect, init as load_default_route
from tools.config import config
from tools.paths import BASE_DIR
from main import OS


ACCENT = "#007aff"
BG = "#f5f6f7"
CARD_BG = "#ffffff"
TEXT_MAIN = "#0a0a0a"
TEXT_MUTED = "#6b6b6b"
BORDER = "#e5e7eb"


def pace_text(speed_mps: float) -> str:
    if speed_mps <= 0:
        return "--"
    sec_per_km = 1000.0 / speed_mps
    minutes = int(sec_per_km // 60)
    seconds = int(sec_per_km % 60)
    return f"{minutes}:{seconds:02d} 分/公里"


class IOSRealRunApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("iOSRealRun · 模拟跑步")
        self.root.configure(bg=BG)
        self.root.geometry("980x680")
        self.root.minsize(880, 640)

        self.speed_var = tk.DoubleVar(value=float(config.v))
        self.route_path = tk.StringVar(value=str(config.routeConfig))
        self.device_status = tk.StringVar(value="未连接")
        self.device_subtitle = tk.StringVar(value="等待连接")
        self.running = False
        self.connected = False
        self.loc = []
        self.stop_event = None
        self.run_thread = None

        self._build_style()
        self._build_layout()
        self._bind_events()
        self._load_default_route()
        self._log("准备就绪，先连接设备或选择路线后开始")

    def _build_style(self):
        self.root.option_add("*Font", "Helvetica 12")
        self.root.option_add("*Button.Font", "Helvetica 12")

    def _build_layout(self):
        top = tk.Frame(self.root, bg=BG, padx=24, pady=18)
        top.pack(fill="both", expand=True)

        header = tk.Frame(top, bg=CARD_BG, padx=18, pady=16, highlightthickness=1)
        header.configure(highlightbackground=BORDER, highlightcolor=BORDER)
        header.pack(fill="x", pady=(0, 14))

        title_frame = tk.Frame(header, bg=CARD_BG)
        title_frame.pack(side="left", anchor="w")
        tk.Label(title_frame, text="iOS Real Run", bg=CARD_BG, fg=TEXT_MAIN, font=("Helvetica", 18, "bold")).pack(
            anchor="w"
        )
        tk.Label(
            title_frame,
            text="一键连接 · 设定速度 · 开始模拟，界面风格贴近 iOS",
            bg=CARD_BG,
            fg=TEXT_MUTED,
            font=("Helvetica", 11),
        ).pack(anchor="w", pady=(4, 0))

        status_frame = tk.Frame(header, bg=CARD_BG)
        status_frame.pack(side="right", anchor="e")
        self.status_dot = tk.Canvas(status_frame, width=14, height=14, bg=CARD_BG, highlightthickness=0)
        self.status_dot.pack(side="left", padx=(0, 8))
        self._set_status_dot("#c7c7cc")
        tk.Label(status_frame, textvariable=self.device_status, bg=CARD_BG, fg=TEXT_MAIN, font=("Helvetica", 13, "bold")).pack(side="left")
        tk.Label(status_frame, textvariable=self.device_subtitle, bg=CARD_BG, fg=TEXT_MUTED, font=("Helvetica", 10)).pack(
            side="left", padx=(8, 0)
        )

        grid = tk.Frame(top, bg=BG)
        grid.pack(fill="both", expand=True)
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)

        # Device card
        self.device_card = self._card(grid)
        self.device_card.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        tk.Label(self.device_card, text="设备", bg=CARD_BG, fg=TEXT_MAIN, font=("Helvetica", 14, "bold")).pack(anchor="w")
        tk.Label(
            self.device_card,
            textvariable=self.device_subtitle,
            bg=CARD_BG,
            fg=TEXT_MUTED,
            font=("Helvetica", 11),
        ).pack(anchor="w", pady=(2, 10))
        tk.Button(
            self.device_card,
            text="连接设备",
            bg=ACCENT,
            fg="white",
            activebackground="#0a84ff",
            activeforeground="white",
            relief="flat",
            padx=16,
            pady=10,
            command=self.connect_device,
        ).pack(side="left", padx=(0, 8))
        tk.Button(
            self.device_card,
            text="重置定位",
            bg="#eef2f7",
            fg=TEXT_MAIN,
            activebackground="#e3e7ed",
            relief="flat",
            padx=14,
            pady=10,
            command=self.reset_location,
        ).pack(side="left")

        # Route card
        self.route_card = self._card(grid)
        self.route_card.grid(row=0, column=1, sticky="nsew", padx=(12, 0))
        tk.Label(self.route_card, text="路线", bg=CARD_BG, fg=TEXT_MAIN, font=("Helvetica", 14, "bold")).pack(anchor="w")
        tk.Label(
            self.route_card,
            textvariable=self.route_path,
            bg=CARD_BG,
            fg=TEXT_MUTED,
            font=("Helvetica", 10),
            wraplength=360,
            justify="left",
        ).pack(anchor="w", pady=(4, 8))
        tk.Frame(self.route_card, height=1, bg=BORDER).pack(fill="x", pady=4)
        tk.Button(
            self.route_card,
            text="选择路线文件",
            bg="#eef2f7",
            fg=TEXT_MAIN,
            activebackground="#e3e7ed",
            relief="flat",
            padx=14,
            pady=10,
            command=self.pick_route,
        ).pack(side="left", padx=(0, 8))
        tk.Button(
            self.route_card,
            text="重新载入默认",
            bg="#eef2f7",
            fg=TEXT_MAIN,
            activebackground="#e3e7ed",
            relief="flat",
            padx=14,
            pady=10,
            command=self._load_default_route,
        ).pack(side="left")

        # Speed + actions card
        self.speed_card = self._card(top)
        self.speed_card.pack(fill="x", pady=12)
        tk.Label(self.speed_card, text="速度与控制", bg=CARD_BG, fg=TEXT_MAIN, font=("Helvetica", 14, "bold")).pack(
            anchor="w"
        )
        slider_frame = tk.Frame(self.speed_card, bg=CARD_BG)
        slider_frame.pack(fill="x", pady=(10, 4))
        tk.Label(slider_frame, text="配速 (m/s)", bg=CARD_BG, fg=TEXT_MUTED, font=("Helvetica", 11)).pack(
            anchor="w"
        )
        scale = tk.Scale(
            slider_frame,
            from_=2.0,
            to=6.5,
            orient="horizontal",
            resolution=0.1,
            showvalue=False,
            variable=self.speed_var,
            troughcolor="#e5e7eb",
            highlightthickness=0,
            bg=CARD_BG,
            length=520,
            activebackground=ACCENT,
            command=lambda _: self._update_speed_label(),
        )
        scale.pack(fill="x", pady=6)
        self.speed_info = tk.Label(
            slider_frame,
            text=self._speed_summary(),
            bg=CARD_BG,
            fg=TEXT_MAIN,
            font=("Helvetica", 12, "bold"),
        )
        self.speed_info.pack(anchor="w")

        action_bar = tk.Frame(self.speed_card, bg=CARD_BG)
        action_bar.pack(fill="x", pady=(12, 0))
        self.start_btn = tk.Button(
            action_bar,
            text="开始模拟",
            bg=ACCENT,
            fg="white",
            activebackground="#0a84ff",
            activeforeground="white",
            relief="flat",
            padx=18,
            pady=12,
            command=self.start_run,
        )
        self.start_btn.pack(side="left", padx=(0, 10))
        self.stop_btn = tk.Button(
            action_bar,
            text="停止",
            bg="#f8dcdc",
            fg="#c92b2b",
            activebackground="#f5c9c9",
            relief="flat",
            padx=18,
            pady=12,
            command=self.stop_run,
            state="disabled",
        )
        self.stop_btn.pack(side="left")

        # Log view
        log_card = self._card(top)
        log_card.pack(fill="both", expand=True, pady=4)
        tk.Label(log_card, text="状态与输出", bg=CARD_BG, fg=TEXT_MAIN, font=("Helvetica", 14, "bold")).pack(
            anchor="w"
        )
        self.log_text = scrolledtext.ScrolledText(
            log_card,
            height=14,
            bg="#f7f8fa",
            fg="#111",
            relief="flat",
            wrap="word",
            state="disabled",
            font=("Consolas", 10),
        )
        self.log_text.pack(fill="both", expand=True, pady=(8, 4))
        tk.Button(
            log_card,
            text="清空",
            bg="#eef2f7",
            fg=TEXT_MAIN,
            activebackground="#e3e7ed",
            relief="flat",
            padx=10,
            pady=6,
            command=self._clear_log,
        ).pack(anchor="e")

    def _bind_events(self):
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _card(self, parent):
        frame = tk.Frame(parent, bg=CARD_BG, padx=18, pady=16, highlightthickness=1)
        frame.configure(highlightbackground=BORDER, highlightcolor=BORDER)
        return frame

    def _set_status_dot(self, color):
        self.status_dot.delete("all")
        self.status_dot.create_oval(2, 2, 12, 12, fill=color, outline=color)

    def _speed_summary(self):
        spd = self.speed_var.get()
        return f"{spd:.1f} m/s · {pace_text(spd)}"

    def _update_speed_label(self):
        self.speed_info.configure(text=self._speed_summary())

    def _load_default_route(self):
        try:
            loc = load_default_route()
            self.loc = loc
            self.route_path.set(str(config.routeConfig))
            self._log("已载入默认路线")
        except Exception as exc:
            self._log(f"读取默认路线失败: {exc}")
            messagebox.showerror("读取路线失败", str(exc), parent=self.root)

    def pick_route(self):
        file_path = filedialog.askopenfilename(
            title="选择路线文件",
            filetypes=[("Route txt", "*.txt"), ("All files", "*.*")],
            initialdir=str(Path(BASE_DIR)),
        )
        if not file_path:
            return
        try:
            with open(file_path, encoding="utf-8") as f:
                content = f.read()
            loc = parseRoute.split(content)
            self.loc = loc
            self.route_path.set(str(file_path))
            self._log("已载入自定义路线")
        except Exception as exc:
            messagebox.showerror("读取路线失败", str(exc), parent=self.root)
            self._log(f"读取路线失败: {exc}")

    def connect_device(self):
        if self.running:
            self._log("正在模拟中，稍后再连接设备")
            return
        self.device_status.set("连接中…")
        self.device_subtitle.set("请解锁设备，按提示操作")
        self._set_status_dot("#f59e0b")
        thread = threading.Thread(target=self._connect_worker, daemon=True)
        thread.start()

    def _connect_worker(self):
        try:
            res = device_connect(prompt_fn=self._prompt, log_fn=self._log)
            if res == 0:
                self.connected = True
                self.device_status.set("已连接")
                self.device_subtitle.set("镜像已挂载，可以开始")
                self._set_status_dot("#30d158")
            else:
                self.connected = False
                self.device_status.set("未连接")
                self.device_subtitle.set("请检查数据线或镜像文件")
                self._set_status_dot("#ff3b30")
        except Exception as exc:
            self.connected = False
            self.device_status.set("未连接")
            self.device_subtitle.set("连接失败")
            self._set_status_dot("#ff3b30")
            self._log(f"连接失败: {exc}")
            self._alert("连接失败", str(exc))

    def start_run(self):
        if self.running:
            return
        if not self.loc:
            self._alert("缺少路线", "请先加载路线文件")
            return
        if not self.connected:
            self._alert("未连接设备", "请先连接设备再开始")
            return

        self.stop_event = threading.Event()
        self.running = True
        self.start_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        thread = threading.Thread(target=self._run_worker, daemon=True)
        thread.start()

    def _run_worker(self):
        speed = self.speed_var.get()
        self._log(f"开始模拟 · 目标 {speed:.1f} m/s")
        try:
            if OS == "win":
                utils.setDisplayRequired()
            runner.run(self.loc, speed, log=self._log, stop_event=self.stop_event)
        except Exception as exc:
            self._log(f"运行失败: {exc}")
            self._alert("运行失败", str(exc))
        finally:
            try:
                utils.resetLoc()
            except Exception:
                pass
            if OS == "win":
                try:
                    utils.resetDisplayRequired()
                except Exception:
                    pass
            self.running = False
            self.stop_event = None
            self.start_btn.configure(state="normal")
            self.stop_btn.configure(state="disabled")
            self._log("已停止")

    def stop_run(self):
        if not self.running:
            return
        if self.stop_event:
            self.stop_event.set()
        self._log("正在停止，请稍候…")

    def reset_location(self):
        try:
            utils.resetLoc()
            self._log("已重置定位")
        except Exception as exc:
            self._alert("重置失败", str(exc))
            self._log(f"重置定位失败: {exc}")

    def _prompt(self, message: str):
        done = threading.Event()

        def _show():
            messagebox.showinfo("需要操作", message, parent=self.root)
            done.set()

        self.root.after(0, _show)
        done.wait()

    def _alert(self, title, message):
        self.root.after(0, lambda: messagebox.showerror(title, message, parent=self.root))

    def _log(self, text: str):
        def append():
            self.log_text.configure(state="normal")
            self.log_text.insert("end", f"[{time.strftime('%H:%M:%S')}] {text}\n")
            self.log_text.see("end")
            self.log_text.configure(state="disabled")

        self.root.after(0, append)

    def _clear_log(self):
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")

    def _on_close(self):
        if self.running and self.stop_event:
            self.stop_event.set()
            time.sleep(0.3)
        try:
            utils.resetLoc()
        except Exception:
            pass
        self.root.destroy()


def launch_ui():
    root = tk.Tk()
    IOSRealRunApp(root)
    root.mainloop()
