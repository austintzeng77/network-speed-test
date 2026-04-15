"""
main.py
Network Speed Test Tool — 程式入口
Version: 1.0.0
執行方式：python main.py
"""

import sys
import os
import traceback

# 確保同目錄下的模組可以被 import
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def main():
    try:
        from ui_main import NetworkSpeedApp
        app = NetworkSpeedApp()
        app.mainloop()
    except Exception:
        # 發生未預期錯誤時，寫入 error.log 並用對話框顯示
        err_msg = traceback.format_exc()
        log_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "error.log")
        with open(log_path, "w", encoding="utf-8") as f:
            f.write(err_msg)

        # 嘗試用 tkinter 彈窗顯示錯誤
        try:
            import tkinter as tk
            from tkinter import messagebox
            root = tk.Tk()
            root.withdraw()
            messagebox.showerror(
                "程式啟動失敗",
                f"發生錯誤，詳細資訊已儲存至：\n{log_path}\n\n"
                f"錯誤摘要：\n{err_msg[-500:]}"
            )
            root.destroy()
        except Exception:
            pass

        # 同時印到 console
        print("=" * 50)
        print("[錯誤] 程式啟動失敗，詳細資訊：")
        print("=" * 50)
        print(err_msg)
        print(f"錯誤記錄已儲存至：{log_path}")
        input("\n按 Enter 鍵關閉視窗...")
        sys.exit(1)


if __name__ == "__main__":
    main()
