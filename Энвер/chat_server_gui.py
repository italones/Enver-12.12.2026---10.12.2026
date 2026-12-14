import tkinter as tk
from tkinter import ttk, scrolledtext
from chat_server_core import ChatServerCore

class ServerWindow:
    def __init__(self, root):
        self.root = root
        root.title("Чат-сервер")

        self.core = ChatServerCore(host="0.0.0.0", port=5001)

        top = ttk.Frame(root, padding=8)
        top.pack(fill="x")
        ttk.Label(top, text="Порт:").pack(side="left")
        self.port_entry = ttk.Entry(top, width=8)
        self.port_entry.insert(0, "5001")
        self.port_entry.pack(side="left", padx=4)

        self.start_btn = ttk.Button(top, text="Запустить", command=self.start)
        self.start_btn.pack(side="left", padx=4)
        self.stop_btn = ttk.Button(top, text="Остановить", command=self.stop, state="disabled")
        self.stop_btn.pack(side="left", padx=4)

        self.log = scrolledtext.ScrolledText(root, height=20, state="disabled")
        self.log.pack(fill="both", expand=True, padx=8, pady=8)

        self.status = tk.StringVar(value="Остановлен")
        ttk.Label(root, textvariable=self.status).pack(fill="x", padx=8, pady=4)

    def log_line(self, s):
        self.log.configure(state="normal")
        self.log.insert("end", s + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def start(self):
        try:
            self.core.port = int(self.port_entry.get())
            self.core.start()
            self.status.set(f"Запущен на {self.core.port}")
            self.start_btn.configure(state="disabled")
            self.stop_btn.configure(state="normal")
            self.log_line(f"[+] Сервер запущен на порту {self.core.port}")
        except Exception as e:
            self.log_line(f"[!] Ошибка: {e}")

    def stop(self):
        self.core.stop()
        self.status.set("Остановлен")
        self.start_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled")
        self.log_line("[+] Сервер остановлен")


if __name__ == "__main__":
    root = tk.Tk()
    ServerWindow(root)
    root.mainloop()