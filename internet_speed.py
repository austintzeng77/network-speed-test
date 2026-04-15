"""
internet_speed.py
外網測速模組 — 使用 speedtest-cli 量測 Download / Upload / Ping
"""

import speedtest
import threading


class InternetSpeedTest:
    def __init__(self, on_progress=None, on_result=None, on_error=None):
        """
        on_progress(step: str, percent: int) — 進度回呼
        on_result(result: dict)              — 完成回呼
        on_error(msg: str)                  — 錯誤回呼
        """
        self.on_progress = on_progress or (lambda s, p: None)
        self.on_result   = on_result   or (lambda r: None)
        self.on_error    = on_error    or (lambda e: None)

    def run(self):
        """在背景 Thread 中執行測速"""
        t = threading.Thread(target=self._measure, daemon=True)
        t.start()

    def _measure(self):
        try:
            self.on_progress("正在尋找最佳伺服器...", 10)
            st = speedtest.Speedtest(secure=True)
            st.get_best_server()

            self.on_progress("測試 Ping 延遲...", 25)
            ping = st.results.ping

            self.on_progress("測試下載速度...", 40)
            download = st.download() / 1_000_000  # bps → Mbps

            self.on_progress("測試上傳速度...", 75)
            upload = st.upload() / 1_000_000      # bps → Mbps

            self.on_progress("完成！", 100)

            server = st.results.server
            result = {
                "type":     "外網",
                "ping":     round(ping, 2),
                "download": round(download, 2),
                "upload":   round(upload, 2),
                "server":   f"{server.get('name','?')}, {server.get('country','?')}",
            }
            self.on_result(result)

        except speedtest.ConfigRetrievalError:
            self.on_error("無法連線至測速伺服器，請確認網路連線。")
        except Exception as e:
            self.on_error(f"外網測速發生錯誤：{e}")
