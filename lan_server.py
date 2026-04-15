"""
lan_server.py
內網測速 Server 端 — 監聽 TCP 連線並接收資料以計算速度
"""

import socket
import threading
import time


BUFFER_SIZE  = 65536        # 每次接收的 bytes
DEFAULT_PORT = 5201


class LanServer:
    def __init__(self, port=DEFAULT_PORT, on_status=None, on_result=None, on_error=None):
        self.port       = port
        self.on_status  = on_status  or (lambda msg: None)
        self.on_result  = on_result  or (lambda r: None)
        self.on_error   = on_error   or (lambda e: None)
        self._running   = False
        self._server_sock = None

    def start(self):
        """啟動 Server（背景 Thread）"""
        self._running = True
        t = threading.Thread(target=self._listen, daemon=True)
        t.start()

    def stop(self):
        self._running = False
        if self._server_sock:
            try:
                self._server_sock.close()
            except Exception:
                pass

    def _listen(self):
        try:
            self._server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self._server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self._server_sock.bind(("0.0.0.0", self.port))
            self._server_sock.listen(1)
            self._server_sock.settimeout(1.0)

            try:
                local_ip = socket.gethostbyname(socket.gethostname())
            except Exception:
                # 部分環境 DNS 解析可能失敗，改用備用方式取得 IP
                try:
                    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                    s.connect(("8.8.8.8", 80))
                    local_ip = s.getsockname()[0]
                    s.close()
                except Exception:
                    local_ip = "127.0.0.1"
            self.on_status(f"Server 已啟動，IP: {local_ip}，Port: {self.port}，等待連線...")

            while self._running:
                try:
                    conn, addr = self._server_sock.accept()
                except socket.timeout:
                    continue

                self.on_status(f"用戶端已連線：{addr[0]}")
                self._handle_client(conn, addr)

        except Exception as e:
            if self._running:
                self.on_error(f"Server 錯誤：{e}")

    def _handle_client(self, conn, addr):
        try:
            total_bytes = 0
            start_time  = time.perf_counter()

            while True:
                data = conn.recv(BUFFER_SIZE)
                if not data:
                    break
                total_bytes += len(data)

            elapsed = time.perf_counter() - start_time
            speed_mbps = (total_bytes * 8) / elapsed / 1_000_000 if elapsed > 0 else 0

            result = {
                "type":     "內網",
                "ping":     None,
                "download": round(speed_mbps, 2),
                "upload":   None,
                "server":   f"來自 {addr[0]}",
            }
            self.on_result(result)
            self.on_status(f"測速完成：{speed_mbps:.2f} Mbps（來自 {addr[0]}）")
        except Exception as e:
            self.on_error(f"處理用戶端錯誤：{e}")
        finally:
            conn.close()
