"""
logger.py
測速歷史紀錄儲存模組 — 匯出 CSV
"""

import csv
import os
from datetime import datetime


class SpeedLogger:
    def __init__(self):
        self.records = []   # list of dict

    def add(self, result: dict):
        """新增一筆測速結果，自動補上時間戳記"""
        entry = {
            "時間":   datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "類型":   result.get("type", "—"),
            "下載(Mbps)": result.get("download") if result.get("download") is not None else "—",
            "上傳(Mbps)": result.get("upload")   if result.get("upload")   is not None else "—",
            "Ping(ms)":   result.get("ping")     if result.get("ping")     is not None else "—",
            "伺服器":  result.get("server", "—"),
        }
        self.records.append(entry)
        return entry

    def save_csv(self, filepath: str) -> bool:
        """儲存為 CSV 檔案，成功回傳 True"""
        if not self.records:
            return False
        try:
            with open(filepath, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.DictWriter(f, fieldnames=list(self.records[0].keys()))
                writer.writeheader()
                writer.writerows(self.records)
            return True
        except Exception:
            return False

    def clear(self):
        self.records.clear()
