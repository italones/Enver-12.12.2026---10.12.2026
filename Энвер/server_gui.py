import tkinter as tk
from tkinter import ttk, scrolledtext
from server_core import ServerCore


class ServerApp:
    def __init__(self, root):
        self.root = root
        root.title("Сервер")

        self.core = ServerCore(
            on_message=self._on_message,
            on_status=self._on_status,
            on_disconnect=self._on_disconnect,
        )

        # --- Панель управления ---
        top = ttk.Frame(root, padding=8)
        top.pack(fill="x")

        ttk.Label(top, text="IP:").grid(row=0, column=0, sticky="w")
        self.ip_entry = ttk.Entry(top, width=15)
        self.ip_entry.insert(0, "127.0.0.1")
        self.ip_entry.grid(row=0, column=1, padx=4)

        ttk.Label(top, text="Порт:").grid(row=0, column=2, sticky="w")
        self.port_entry = ttk.Entry(top, width=8)
        self.port_entry.insert(0, "5000")
        self.port_entry.grid(row=0, column=3, padx=4)

        self.start_btn = ttk.Button(top, text="Запустить сервер", command=self.start_server)
        self.start_btn.grid(row=0, column=4, padx=4)

        self.stop_btn = ttk.Button(top, text="Остановить", command=self.stop_server, state="disabled")
        self.stop_btn.grid(row=0, column=5, padx=4)

        # --- Режим ответа ---
        mode_frame = ttk.LabelFrame(root, text="Режим ответа сервера", padding=8)
        mode_frame.pack(fill="x", padx=8, pady=4)

        self.mode_var = tk.StringVar(value="human")
        ttk.Radiobutton(mode_frame, text="Человек (ввожу ответ вручную)",
                        variable=self.mode_var, value="human").pack(anchor="w")
        ttk.Radiobutton(mode_frame, text="Компьютер (случайная фраза)",
                        variable=self.mode_var, value="computer").pack(anchor="w")

        # --- Чат ---
        self.chat = scrolledtext.ScrolledText(root, height=15, state="disabled")
        self.chat.pack(fill="both", expand=True, padx=8, pady=4)

        # --- Ввод ---
        bottom = ttk.Frame(root, padding=8)
        bottom.pack(fill="x")

        self.msg_entry = ttk.Entry(bottom)
        self.msg_entry.pack(side="left", fill="x", expand=True)
        self.msg_entry.bind("<Return>", lambda e: self.send_message())

        ttk.Button(bottom, text="Отправить", command=self.send_message).pack(side="left", padx=4)
        ttk.Button(bottom, text="Отправить фразу компьютера", command=self.send_auto).pack(side="left", padx=4)

        self.status_var = tk.StringVar(value="Не запущен")
        ttk.Label(root, textvariable=self.status_var).pack(fill="x", padx=8, pady=4)

    def _append(self, text, who="system"):
        self.chat.configure(state="normal")
        self.chat.insert("end", f"{who}: {text}\n")
        self.chat.see("end")
        self.chat.configure(state="disabled")

    def start_server(self):
        host = self.ip_entry.get().strip()
        try:
            port = int(self.port_entry.get().strip())
        except ValueError:
            self._append("Некорректный порт", "system")
            return
        try:
            self.core.start(host, port)
            self.start_btn.configure(state="disabled")
            self.stop_btn.configure(state="normal")
        except Exception as e:
            self._append(f"Ошибка запуска: {e}", "system")

    def stop_server(self):
        self.core.stop()
        self.start_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled")

    def _on_message(self, text):
        # приходит из потока — перебрасываем в UI-поток
        self.root.after(0, self._append, text, "Клиент")
        if text.strip().lower() != "bye":
            if self.mode_var.get() == "computer":
                self.root.after(0, self.send_auto)

    def _on_status(self, text):
        self.root.after(0, self._append, text, "system")
        self.root.after(0, self.status_var.set, text)

    def _on_disconnect(self):
        self.root.after(0, self._append, "Клиент отключился", "system")
        self.root.after(0, lambda: self.start_btn.configure(state="normal"))
        self.root.after(0, lambda: self.stop_btn.configure(state="disabled"))

    def send_message(self):
        text = self.msg_entry.get().strip()
        if not text:
            return
        self.msg_entry.delete(0, "end")
        self._append(text, "Сервер")
        self.core.send_message(text)
        if text.strip().lower() == "bye":
            self.stop_server()

    def send_auto(self):
        from phrases import random_phrase
        text = random_phrase()
        self._append(text, "Сервер (компьютер)")
        self.core.send_message(text)


if __name__ == "__main__":
    root = tk.Tk()
    ServerApp(root)
    root.mainloop()