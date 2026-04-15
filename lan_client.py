"""
lan_client.py
內網測速 Client 端 — 連線至 Server 並傳送資料計算速度
"""

import socket
import threading
import time
import os


SEND_DURATION = 10          # 傳送持續時間（秒）
BUFFER_SIZE   = 65536       # 每次傳送的 bytes
DEFAULT_PORT  = 5201
PAYLOAD       = os.urandom(BUFFER_SIZE)   # 隨機填充資料


class LanClient:
    def __init__(self, server_ip, port=DEFAULT_PORT,
                 on_progress=None, on_result=None, on_error=None):
        self.server_ip   = server_ip
        self.port        = port
        self.on_progress = on_progress or (lambda s, p: None)
        self.on_result   = on_result   or (lambda r: None)
        self.on_error    = on_error    or (lambda e: None)

    def run(self):
        t = threading.Thread(target=self._measure, daemon=True)
        t.start()

    def _measure(self):
        try:
            self.on_progress(f"連線至 {self.server_ip}:{self.port}...", 10)

            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(10)
            sock.connect((self.server_ip, self.port))
            sock.settimeout(None)

            self.on_progress("已連線，開始傳輸資料...", 30)

            total_bytes = 0
            start_time  = time.perf_counter()
            deadline    = start_time + SEND_DURATION

            while time.perf_counter() < deadline:
                sock.sendall(PAYLOAD)
                total_bytes += len(PAYLOAD)
                elapsed  = time.perf_counter() - start_time
                percent  = min(30 + int((elapsed / SEND_DURATION) * 65), 94)
                self.on_progress(f"傳輸中... {total_bytes / 1_048_576:.1f} MB", percent)

            sock.close()

            elapsed    = time.perf_counter() - start_time
            speed_mbps = (total_bytes * 8) / elapsed / 1_000_000

            self.on_progress("完成！", 100)

            result = {
                "type":     "內網",
                "ping":     None,
                "download": None,
                "upload":   round(speed_mbps, 2),
                "server":   self.server_ip,
            }
            self.on_result(result)

        except ConnectionRefusedError:
            self.on_error(f"無法連線至 {self.server_ip}:{self.port}，請確認 Server 已啟動。")
        except socket.timeout:
            self.on_error(f"連線逾時，請確認 IP 位址正確：{self.server_ip}")
        except Exception as e:
            self.on_error(f"內網測速錯誤：{e}")
