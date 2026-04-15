"""
ui_main.py
Tkinter 主視窗 — Network Speed Test Tool
Version: 1.0.0
"""

APP_VERSION = "v1.0.0"

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading
import datetime

# ── matplotlib 嵌入 Tkinter 的正確做法 ───────────────────────
# 不設定全域 backend，直接使用 Figure + FigureCanvasTkAgg
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.dates as mdates

from internet_speed import InternetSpeedTest
from lan_server import LanServer
from lan_client import LanClient
from logger import SpeedLogger


# ── 顏色主題 ─────────────────────────────────────────────
BG      = "#1e1e2e"
PANEL   = "#2a2a3e"
ACCENT  = "#7c3aed"
TEXT    = "#e2e8f0"
SUBTEXT = "#94a3b8"
GREEN   = "#22c55e"
YELLOW  = "#f59e0b"
RED     = "#ef4444"
CARD_BG = "#313148"


def speed_color(mbps):
    if mbps is None:
        return SUBTEXT
    if mbps >= 100:
        return GREEN
    if mbps >= 30:
        return YELLOW
    return RED


class NetworkSpeedApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f"Network Speed Test Tool  {APP_VERSION}")
        self.configure(bg=BG)
        self.resizable(True, True)
        self.minsize(860, 620)

        self.logger     = SpeedLogger()
        self.lan_server = None
        self._mode      = tk.StringVar(value="internet")

        # 圖表資料
        self._chart_times = []
        self._chart_dl    = []
        self._chart_ul    = []

        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ─────────────────────── UI 建構 ───────────────────────

    def _build_ui(self):
        # 標題列
        header = tk.Frame(self, bg=ACCENT, height=48)
        header.pack(fill=tk.X)
        header.pack_propagate(False)
        tk.Label(header, text="  Network Speed Test Tool",
                 bg=ACCENT, fg="white",
                 font=("Segoe UI", 14, "bold")).pack(side=tk.LEFT, padx=10, pady=8)
        tk.Label(header, text=APP_VERSION,
                 bg=ACCENT, fg="#ddd6fe",
                 font=("Segoe UI", 9)).pack(side=tk.LEFT, padx=4, pady=10)

        # 主容器
        main = tk.Frame(self, bg=BG)
        main.pack(fill=tk.BOTH, expand=True, padx=12, pady=10)

        # 左側控制欄
        left = tk.Frame(main, bg=PANEL, width=230)
        left.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        left.pack_propagate(False)
        self._build_left(left)

        # 右側內容
        right = tk.Frame(main, bg=BG)
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self._build_right(right)

    # ── 左側控制欄 ────────────────────────────────────────

    def _build_left(self, parent):
        tk.Label(parent, text="測速模式", bg=PANEL, fg=SUBTEXT,
                 font=("Segoe UI", 9)).pack(anchor=tk.W, padx=14, pady=(16, 4))

        modes = [
            ("外網測速 (Internet)", "internet"),
            ("內網 Server",         "lan_server"),
            ("內網 Client",         "lan_client"),
        ]
        for text, val in modes:
            tk.Radiobutton(parent, text=text, variable=self._mode, value=val,
                           command=self._on_mode_change,
                           bg=PANEL, fg=TEXT, selectcolor=ACCENT,
                           activebackground=PANEL, activeforeground=TEXT,
                           font=("Segoe UI", 10)).pack(anchor=tk.W, padx=14, pady=3)

        # Server IP 輸入（只在 Client 模式顯示）
        self._ip_frame = tk.Frame(parent, bg=PANEL)
        tk.Label(self._ip_frame, text="Server IP", bg=PANEL, fg=SUBTEXT,
                 font=("Segoe UI", 9)).pack(anchor=tk.W, padx=14, pady=(10, 2))
        self._ip_var = tk.StringVar(value="192.168.1.100")
        self._ip_entry = tk.Entry(self._ip_frame, textvariable=self._ip_var,
                                  bg=CARD_BG, fg=TEXT, insertbackground=TEXT,
                                  relief=tk.FLAT, font=("Consolas", 10), width=18)
        self._ip_entry.pack(padx=14, pady=2, ipady=4)

        tk.Frame(parent, bg=SUBTEXT, height=1).pack(fill=tk.X, padx=14, pady=12)

        # 開始按鈕
        self._btn_start = tk.Button(parent, text="▶  開始測速",
                                    command=self._start_test,
                                    bg=ACCENT, fg="white",
                                    font=("Segoe UI", 11, "bold"),
                                    relief=tk.FLAT, cursor="hand2",
                                    activebackground="#6d28d9")
        self._btn_start.pack(fill=tk.X, padx=14, pady=4, ipady=8)

        # 儲存 Log 按鈕
        self._btn_save = tk.Button(parent, text="  儲存 Log (CSV)",
                                   command=self._save_log,
                                   bg=CARD_BG, fg=TEXT,
                                   font=("Segoe UI", 10),
                                   relief=tk.FLAT, cursor="hand2",
                                   activebackground="#3a3a55")
        self._btn_save.pack(fill=tk.X, padx=14, pady=4, ipady=6)

        # 清除記錄按鈕
        tk.Button(parent, text="  清除記錄",
                  command=self._clear_history,
                  bg=CARD_BG, fg=SUBTEXT,
                  font=("Segoe UI", 9),
                  relief=tk.FLAT, cursor="hand2",
                  activebackground="#3a3a55").pack(fill=tk.X, padx=14, pady=4, ipady=5)

        tk.Frame(parent, bg=SUBTEXT, height=1).pack(fill=tk.X, padx=14, pady=12)

        # 進度條區域
        tk.Label(parent, text="進度", bg=PANEL, fg=SUBTEXT,
                 font=("Segoe UI", 9)).pack(anchor=tk.W, padx=14)
        self._progress_var = tk.IntVar(value=0)
        self._progressbar = ttk.Progressbar(parent, variable=self._progress_var,
                                            maximum=100, mode="determinate",
                                            length=200)
        self._progressbar.pack(padx=14, pady=6, fill=tk.X)

        self._status_var = tk.StringVar(value="就緒")
        tk.Label(parent, textvariable=self._status_var,
                 bg=PANEL, fg=SUBTEXT, font=("Segoe UI", 8),
                 wraplength=200, justify=tk.LEFT).pack(padx=14, pady=2)

        self._on_mode_change()

    # ── 右側內容 ──────────────────────────────────────────

    def _build_right(self, parent):
        # 儀表板卡片
        cards_frame = tk.Frame(parent, bg=BG)
        cards_frame.pack(fill=tk.X, pady=(0, 8))

        self._lbl_dl   = self._make_card(cards_frame, "下載速度",  "— Mbps")
        self._lbl_ul   = self._make_card(cards_frame, "上傳速度",  "— Mbps")
        self._lbl_ping = self._make_card(cards_frame, "Ping 延遲", "— ms")
        self._lbl_srv  = self._make_card(cards_frame, "伺服器",    "—", wide=True)

        # 折線圖（使用 Figure 直接嵌入，不依賴全域 backend）
        chart_frame = tk.Frame(parent, bg=PANEL, bd=0)
        chart_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 8))

        self._fig = Figure(figsize=(6, 2.5), facecolor=PANEL)
        self._ax  = self._fig.add_subplot(111)
        self._ax.set_facecolor(CARD_BG)
        self._ax.tick_params(colors=SUBTEXT)
        for spine in self._ax.spines.values():
            spine.set_edgecolor(SUBTEXT)
        self._ax.set_title("歷史速度趨勢", color=TEXT, fontsize=9)
        self._ax.set_ylabel("Mbps", color=SUBTEXT, fontsize=8)
        self._ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
        self._fig.tight_layout(pad=1.2)

        self._canvas = FigureCanvasTkAgg(self._fig, master=chart_frame)
        self._canvas.draw()
        self._canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True, padx=4, pady=4)

        # 歷史紀錄列表
        hist_frame = tk.Frame(parent, bg=PANEL)
        hist_frame.pack(fill=tk.X)

        tk.Label(hist_frame, text="歷史紀錄", bg=PANEL, fg=SUBTEXT,
                 font=("Segoe UI", 9)).pack(anchor=tk.W, padx=8, pady=(6, 2))

        cols = ("時間", "類型", "下載(Mbps)", "上傳(Mbps)", "Ping(ms)", "伺服器")
        self._tree = ttk.Treeview(hist_frame, columns=cols, show="headings",
                                  height=5, selectmode="browse")

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview",
                        background=CARD_BG, foreground=TEXT,
                        fieldbackground=CARD_BG, rowheight=24,
                        font=("Segoe UI", 9))
        style.configure("Treeview.Heading",
                        background=PANEL, foreground=SUBTEXT,
                        font=("Segoe UI", 9, "bold"))
        style.map("Treeview", background=[("selected", ACCENT)])

        widths = [130, 70, 100, 100, 80, 160]
        for col, w in zip(cols, widths):
            self._tree.heading(col, text=col)
            self._tree.column(col, width=w, anchor=tk.CENTER)

        scroll = ttk.Scrollbar(hist_frame, orient=tk.VERTICAL, command=self._tree.yview)
        self._tree.configure(yscrollcommand=scroll.set)
        self._tree.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(8, 0), pady=(0, 8))
        scroll.pack(side=tk.LEFT, fill=tk.Y, pady=(0, 8))

    def _make_card(self, parent, title, default, wide=False):
        w = 170 if not wide else 250
        frame = tk.Frame(parent, bg=CARD_BG, width=w, height=80)
        frame.pack(side=tk.LEFT, padx=6, pady=4, ipady=6)
        frame.pack_propagate(False)
        tk.Label(frame, text=title, bg=CARD_BG, fg=SUBTEXT,
                 font=("Segoe UI", 8)).pack(pady=(8, 2))
        var = tk.StringVar(value=default)
        lbl = tk.Label(frame, textvariable=var, bg=CARD_BG, fg=TEXT,
                       font=("Segoe UI", 14, "bold"))
        lbl.pack()
        lbl._var = var
        return lbl

    # ─────────────────────── 事件處理 ─────────────────────

    def _on_mode_change(self):
        mode = self._mode.get()
        if mode == "lan_client":
            self._ip_frame.pack(fill=tk.X)
        else:
            self._ip_frame.pack_forget()

        if mode != "lan_server" and self.lan_server:
            self.lan_server.stop()
            self.lan_server = None

    def _start_test(self):
        mode = self._mode.get()
        self._btn_start.config(state=tk.DISABLED, text="測速中...")
        self._reset_cards()
        self._progress_var.set(0)

        if mode == "internet":
            self._run_internet()
        elif mode == "lan_server":
            self._run_lan_server()
        elif mode == "lan_client":
            self._run_lan_client()

    def _run_internet(self):
        def on_progress(step, percent):
            self.after(0, lambda: self._set_progress(step, percent))

        def on_result(result):
            self.after(0, lambda: self._on_test_done(result))

        def on_error(msg):
            self.after(0, lambda: self._on_test_error(msg))

        tester = InternetSpeedTest(on_progress, on_result, on_error)
        tester.run()

    def _run_lan_server(self):
        def on_status(msg):
            self.after(0, lambda: self._set_progress(msg, 50))

        def on_result(result):
            self.after(0, lambda: self._on_test_done(result))

        def on_error(msg):
            self.after(0, lambda: self._on_test_error(msg))

        self.lan_server = LanServer(on_status=on_status, on_result=on_result, on_error=on_error)
        self.lan_server.start()
        self._set_progress("Server 已啟動，等待 Client 連線...", 50)
        self._btn_start.config(text="停止 Server", state=tk.NORMAL, command=self._stop_server)

    def _stop_server(self):
        if self.lan_server:
            self.lan_server.stop()
            self.lan_server = None
        self._set_progress("Server 已停止", 0)
        self._btn_start.config(state=tk.NORMAL, text="▶  開始測速", command=self._start_test)

    def _run_lan_client(self):
        ip = self._ip_var.get().strip()
        if not ip:
            messagebox.showwarning("缺少資訊", "請輸入 Server IP 位址")
            self._reset_start_btn()
            return

        def on_progress(step, percent):
            self.after(0, lambda: self._set_progress(step, percent))

        def on_result(result):
            self.after(0, lambda: self._on_test_done(result))

        def on_error(msg):
            self.after(0, lambda: self._on_test_error(msg))

        client = LanClient(ip, on_progress=on_progress, on_result=on_result, on_error=on_error)
        client.run()

    # ─────────────────────── 結果處理 ─────────────────────

    def _on_test_done(self, result):
        dl   = result.get("download")
        ul   = result.get("upload")
        ping = result.get("ping")
        srv  = result.get("server", "—")

        self._lbl_dl._var.set(f"{dl} Mbps" if dl is not None else "—")
        self._lbl_dl.config(fg=speed_color(dl))

        self._lbl_ul._var.set(f"{ul} Mbps" if ul is not None else "—")
        self._lbl_ul.config(fg=speed_color(ul))

        self._lbl_ping._var.set(f"{ping} ms" if ping is not None else "—")
        ping_color = GREEN if ping and ping < 50 else (YELLOW if ping and ping < 100 else RED)
        self._lbl_ping.config(fg=ping_color)

        self._lbl_srv._var.set(srv)
        self._lbl_srv.config(fg=TEXT)

        entry = self.logger.add(result)
        self._tree.insert("", 0, values=(
            entry["時間"], entry["類型"],
            entry["下載(Mbps)"], entry["上傳(Mbps)"],
            entry["Ping(ms)"], entry["伺服器"]
        ))

        now = datetime.datetime.now()
        if dl is not None:
            self._chart_times.append(now)
            self._chart_dl.append(dl)
            self._chart_ul.append(ul if ul is not None else 0)
            self._update_chart()

        self._set_progress("測速完成！", 100)
        self._reset_start_btn()

    def _on_test_error(self, msg):
        messagebox.showerror("測速失敗", msg)
        self._set_progress(f"錯誤：{msg[:40]}", 0)
        self._reset_start_btn()

    # ─────────────────────── 圖表更新 ─────────────────────

    def _update_chart(self):
        self._ax.clear()
        self._ax.set_facecolor(CARD_BG)
        self._ax.tick_params(colors=SUBTEXT, labelsize=7)
        for spine in self._ax.spines.values():
            spine.set_edgecolor(SUBTEXT)
        self._ax.set_title("歷史速度趨勢", color=TEXT, fontsize=9)
        self._ax.set_ylabel("Mbps", color=SUBTEXT, fontsize=8)

        if self._chart_dl:
            self._ax.plot(self._chart_times, self._chart_dl,
                          color="#22c55e", marker="o", markersize=4,
                          linewidth=1.5, label="下載")
        if any(v > 0 for v in self._chart_ul):
            self._ax.plot(self._chart_times, self._chart_ul,
                          color="#3b82f6", marker="s", markersize=4,
                          linewidth=1.5, label="上傳")

        self._ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
        self._ax.legend(fontsize=7, facecolor=PANEL, labelcolor=TEXT)
        self._fig.tight_layout(pad=1.2)
        self._canvas.draw()

    # ─────────────────────── 工具方法 ─────────────────────

    def _set_progress(self, status, percent):
        self._status_var.set(status)
        self._progress_var.set(percent)

    def _reset_cards(self):
        for lbl in (self._lbl_dl, self._lbl_ul, self._lbl_ping, self._lbl_srv):
            lbl._var.set("測試中...")
            lbl.config(fg=SUBTEXT)

    def _reset_start_btn(self):
        self._btn_start.config(state=tk.NORMAL, text="▶  開始測速",
                               command=self._start_test)

    def _save_log(self):
        if not self.logger.records:
            messagebox.showinfo("無資料", "尚無測速紀錄可儲存。")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV 檔案", "*.csv"), ("所有檔案", "*.*")],
            initialfile=f"speedtest_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        )
        if path:
            ok = self.logger.save_csv(path)
            if ok:
                messagebox.showinfo("儲存成功", f"Log 已儲存至：\n{path}")
            else:
                messagebox.showerror("儲存失敗", "無法寫入檔案，請確認路徑權限。")

    def _clear_history(self):
        self.logger.clear()
        for item in self._tree.get_children():
            self._tree.delete(item)
        self._chart_times.clear()
        self._chart_dl.clear()
        self._chart_ul.clear()
        self._ax.clear()
        self._canvas.draw()
        self._reset_cards()
        self._set_progress("就緒", 0)

    def _on_close(self):
        if self.lan_server:
            self.lan_server.stop()
        self.destroy()
