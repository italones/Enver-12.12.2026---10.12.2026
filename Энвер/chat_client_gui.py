import tkinter as tk
from tkinter import ttk, scrolledtext, simpledialog, messagebox
from chat_client_core import ClientCore


class ChatClientGUI:
    def __init__(self, root):
        self.root = root
        root.title("Чат-клиент")

        self.core = ClientCore(on_message=self._on_message, on_status=self._on_status)
        self.login = None
        self.is_admin = False

        # --- Подключение ---
        top = ttk.Frame(root, padding=8)
        top.pack(fill="x")
        ttk.Label(top, text="Хост:").pack(side="left")
        self.host_entry = ttk.Entry(top, width=15)
        self.host_entry.insert(0, "127.0.0.1")
        self.host_entry.pack(side="left", padx=4)
        ttk.Label(top, text="Порт:").pack(side="left")
        self.port_entry = ttk.Entry(top, width=8)
        self.port_entry.insert(0, "5001")
        self.port_entry.pack(side="left", padx=4)
        self.connect_btn = ttk.Button(top, text="Подключиться", command=self.connect)
        self.connect_btn.pack(side="left", padx=4)

        # --- Авторизация ---
        auth = ttk.LabelFrame(root, text="Авторизация", padding=8)
        auth.pack(fill="x", padx=8, pady=4)
        ttk.Label(auth, text="Логин:").grid(row=0, column=0, sticky="w")
        self.login_entry = ttk.Entry(auth, width=15)
        self.login_entry.grid(row=0, column=1, padx=4)
        ttk.Label(auth, text="Пароль:").grid(row=0, column=2, sticky="w")
        self.pass_entry = ttk.Entry(auth, width=15, show="*")
        self.pass_entry.grid(row=0, column=3, padx=4)
        ttk.Button(auth, text="Войти", command=self.login_action).grid(row=0, column=4, padx=4)
        ttk.Button(auth, text="Регистрация", command=self.register_action).grid(row=0, column=5, padx=4)

        # --- Вкладки ---
        self.tabs = ttk.Notebook(root)
        self.tabs.pack(fill="both", expand=True, padx=8, pady=4)

        # Общий чат
        self.chat_tab = ttk.Frame(self.tabs)
        self.tabs.add(self.chat_tab, text="Общий чат")
        self.chat = scrolledtext.ScrolledText(self.chat_tab, state="disabled")
        self.chat.pack(fill="both", expand=True)
        entry_bar = ttk.Frame(self.chat_tab, padding=4)
        entry_bar.pack(fill="x")
        self.chat_entry = ttk.Entry(entry_bar)
        self.chat_entry.pack(side="left", fill="x", expand=True)
        self.chat_entry.bind("<Return>", lambda e: self.send_chat())
        ttk.Button(entry_bar, text="Отправить", command=self.send_chat).pack(side="left", padx=4)

        # Личные сообщения
        self.pm_tab = ttk.Frame(self.tabs)
        self.tabs.add(self.pm_tab, text="Личные")
        self.pm_log = scrolledtext.ScrolledText(self.pm_tab, state="disabled")
        self.pm_log.pack(fill="both", expand=True)
        pm_bar = ttk.Frame(self.pm_tab, padding=4)
        pm_bar.pack(fill="x")
        ttk.Label(pm_bar, text="Кому:").pack(side="left")
        self.pm_to = ttk.Combobox(pm_bar, width=15)
        self.pm_to.pack(side="left", padx=4)
        self.pm_entry = ttk.Entry(pm_bar)
        self.pm_entry.pack(side="left", fill="x", expand=True)
        ttk.Button(pm_bar, text="Отправить", command=self.send_pm).pack(side="left", padx=4)

        # Комнаты
        self.room_tab = ttk.Frame(self.tabs)
        self.tabs.add(self.room_tab, text="Комнаты")
        room_top = ttk.Frame(self.room_tab, padding=4)
        room_top.pack(fill="x")
        ttk.Label(room_top, text="Комната:").pack(side="left")
        self.room_combo = ttk.Combobox(room_top, width=20)
        self.room_combo.pack(side="left", padx=4)
        ttk.Button(room_top, text="Создать", command=self.create_room).pack(side="left", padx=2)
        ttk.Button(room_top, text="Войти", command=self.join_room).pack(side="left", padx=2)
        ttk.Button(room_top, text="Выйти", command=self.leave_room).pack(side="left", padx=2)
        self.room_log = scrolledtext.ScrolledText(self.room_tab, state="disabled")
        self.room_log.pack(fill="both", expand=True)
        room_bar = ttk.Frame(self.room_tab, padding=4)
        room_bar.pack(fill="x")
        self.room_entry = ttk.Entry(room_bar)
        self.room_entry.pack(side="left", fill="x", expand=True)
        ttk.Button(room_bar, text="Отправить", command=self.send_room).pack(side="left", padx=4)

        # Админ-панель
        self.admin_tab = ttk.Frame(self.tabs)
        self.tabs.add(self.admin_tab, text="Админ")
        adm_top = ttk.Frame(self.admin_tab, padding=4)
        adm_top.pack(fill="x")
        ttk.Label(adm_top, text="Пользователь:").pack(side="left")
        self.user_combo = ttk.Combobox(adm_top, width=20)
        self.user_combo.pack(side="left", padx=4)
        ttk.Label(adm_top, text="Бан (сек, 0=навсегда):").pack(side="left")
        self.ban_seconds = ttk.Entry(adm_top, width=10)
        self.ban_seconds.insert(0, "0")
        self.ban_seconds.pack(side="left", padx=4)
        ttk.Button(adm_top, text="Забанить", command=self.admin_ban).pack(side="left", padx=2)
        ttk.Button(adm_top, text="Разбанить", command=self.admin_unban).pack(side="left", padx=2)

        cens_frame = ttk.LabelFrame(self.admin_tab, text="Цензура (слова через запятую)", padding=4)
        cens_frame.pack(fill="x", padx=4, pady=4)
        self.censor_entry = ttk.Entry(cens_frame)
        self.censor_entry.pack(side="left", fill="x", expand=True)
        ttk.Button(cens_frame, text="Применить", command=self.apply_censor).pack(side="left", padx=4)

        self.censor_log = scrolledtext.ScrolledText(self.admin_tab, state="disabled", height=10)
        self.censor_log.pack(fill="both", expand=True, padx=4, pady=4)

        # Статус
        self.status_var = tk.StringVar(value="Не подключён")
        ttk.Label(root, textvariable=self.status_var).pack(fill="x", padx=8, pady=4)

    # ---------- Утилиты ----------
    def _append(self, widget, text):
        widget.configure(state="normal")
        widget.insert("end", text + "\n")
        widget.see("end")
        widget.configure(state="disabled")

    # ---------- Подключение ----------
    def connect(self):
        host = self.host_entry.get().strip()
        try:
            port = int(self.port_entry.get().strip())
        except ValueError:
            messagebox.showerror("Ошибка", "Некорректный порт")
            return
        if self.core.connect(host, port):
            self.connect_btn.configure(state="disabled")

    # ---------- Авторизация ----------
    def register_action(self):
        login = self.login_entry.get().strip()
        password = self.pass_entry.get()
        self.core.send({"type": "register", "login": login, "password": password})

    def login_action(self):
        login = self.login_entry.get().strip()
        password = self.pass_entry.get()
        self.login = login
        self.core.send({"type": "login", "login": login, "password": password})

    # ---------- Общий чат ----------
    def send_chat(self):
        text = self.chat_entry.get().strip()
        if not text:
            return
        self.chat_entry.delete(0, "end")
        self.core.send({"type": "chat", "text": text})

    # ---------- Личные ----------
    def send_pm(self):
        to = self.pm_to.get().strip()
        text = self.pm_entry.get().strip()
        if not to or not text:
            return
        self.pm_entry.delete(0, "end")
        self.core.send({"type": "private", "to": to, "text": text})

    # ---------- Комнаты ----------
    def create_room(self):
        room = self.room_combo.get().strip()
        if room:
            self.core.send({"type": "room_create", "room": room})

    def join_room(self):
        room = self.room_combo.get().strip()
        if room:
            self.core.send({"type": "room_join", "room": room})

    def leave_room(self):
        room = self.room_combo.get().strip()
        if room:
            self.core.send({"type": "room_leave", "room": room})

    def send_room(self):
        room = self.room_combo.get().strip()
        text = self.room_entry.get().strip()
        if room and text:
            self.room_entry.delete(0, "end")
            self.core.send({"type": "room_msg", "room": room, "text": text})

    # ---------- Админ ----------
    def admin_ban(self):
        to = self.user_combo.get().strip()
        try:
            sec = int(self.ban_seconds.get().strip() or "0")
        except ValueError:
            sec = 0
        self.core.send({"type": "admin_ban", "to": to, "seconds": sec})

    def admin_unban(self):
        to = self.user_combo.get().strip()
        self.core.send({"type": "admin_unban", "to": to})

    def apply_censor(self):
        words = [w.strip() for w in self.censor_entry.get().split(",") if w.strip()]
        self.core.send({"type": "censor", "words": words})

    # ---------- Приём сообщений ----------
    def _on_message(self, msg: dict):
        self.root.after(0, self._handle_msg, msg)

    def _handle_msg(self, msg: dict):
        t = msg.get("type")

        if t == "auth_ok":
            self._append(self.chat, f"[system] {msg.get('text')}")
            if self.login == "admin":
                self.is_admin = True
                self._append(self.censor_log, "[admin] Вы вошли как администратор")
        elif t == "auth_err":
            messagebox.showerror("Ошибка авторизации", msg.get("text", ""))
        elif t == "chat":
            self._append(self.chat, f"{msg.get('from')}: {msg.get('text')}")
        elif t == "private":
            self._append(self.pm_log, f"{msg.get('from')} -> {msg.get('to', self.login)}: {msg.get('text')}")
        elif t == "room_list":
            rooms = msg.get("rooms", [])
            self.room_combo["values"] = rooms
        elif t == "room_msg":
            room = msg.get("room")
            self._append(self.room_log, f"[{room}] {msg.get('from')}: {msg.get('text')}")
        elif t == "users":
            users = [u["login"] for u in msg.get("users", [])]
            self.user_combo["values"] = users
            self.pm_to["values"] = users
        elif t == "system":
            self._append(self.chat, f"[system] {msg.get('text')}")
        elif t == "censor_hit":
            text = (f"[ЦЕНЗУРА] {msg.get('login')} отправил запрещённые слова: "
                    f"{', '.join(msg.get('words', []))}\n  Исходный текст: {msg.get('text')}")
            self._append(self.censor_log, text)
            if self.is_admin:
                messagebox.showwarning("Цензура", text)

    def _on_status(self, text):
        self.root.after(0, lambda: self.status_var.set(text))


if __name__ == "__main__":
    root = tk.Tk()
    ChatClientGUI(root)
    root.mainloop()