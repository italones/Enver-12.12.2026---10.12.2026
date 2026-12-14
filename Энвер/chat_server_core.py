import socket
import threading
import time
from protocol import (
    T_REGISTER, T_LOGIN, T_AUTH_OK, T_AUTH_ERR, T_CHAT, T_PRIVATE,
    T_ROOM_CREATE, T_ROOM_JOIN, T_ROOM_LEAVE, T_ROOM_LIST, T_ROOM_MSG,
    T_ADMIN_BAN, T_ADMIN_UNBAN, T_USERS, T_CENSOR, T_CENSOR_HIT,
    T_SYSTEM, T_BYE, encode, decode
)

ADMIN_LOGIN = "admin"
ADMIN_PASSWORD = "admin123"
DEFAULT_BANNED = {"мат", "спам", "реклама"}


class ClientConn:
    def __init__(self, sock, addr):
        self.sock = sock
        self.addr = addr
        self.login = None
        self.is_admin = False
        self.lock = threading.Lock()

    def send(self, obj: dict):
        try:
            with self.lock:
                self.sock.sendall(encode(obj))
        except OSError:
            pass


class ChatServerCore:
    def __init__(self, host="0.0.0.0", port=5001):
        self.host = host
        self.port = port
        self.server_sock = None
        self.running = False

        self.clients = {}            # login -> ClientConn
        self.passwords = {}          # login -> password
        self.banned_until = {}       # login -> timestamp (0 = навсегда)
        self.permanent_banned = set()
        self.rooms = {}              # room_name -> set(login)
        self.banned_words = set(DEFAULT_BANNED)

        self.lock = threading.RLock()

    # ---------- Запуск ----------
    def start(self):
        self.server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_sock.bind((self.host, self.port))
        self.server_sock.listen(50)
        self.running = True
        threading.Thread(target=self._accept_loop, daemon=True).start()

    def _accept_loop(self):
        while self.running:
            try:
                sock, addr = self.server_sock.accept()
            except OSError:
                break
            conn = ClientConn(sock, addr)
            threading.Thread(target=self._client_loop, args=(conn,), daemon=True).start()

    # ---------- Обработка клиента ----------
    def _client_loop(self, conn: ClientConn):
        buf = b""
        try:
            while self.running:
                data = conn.sock.recv(4096)
                if not data:
                    break
                buf += data
                while b"\n" in buf:
                    line, buf = buf.split(b"\n", 1)
                    if not line.strip():
                        continue
                    try:
                        msg = decode(line)
                    except Exception:
                        continue
                    self._handle(conn, msg)
        except OSError:
            pass
        finally:
            self._disconnect(conn)

    def _handle(self, conn: ClientConn, msg: dict):
        t = msg.get("type")

        if t == T_REGISTER:
            self._register(conn, msg)
        elif t == T_LOGIN:
            self._login(conn, msg)
        elif not conn.login:
            conn.send({"type": T_AUTH_ERR, "text": "Сначала войдите"})
        elif t == T_CHAT:
            self._chat(conn, msg)
        elif t == T_PRIVATE:
            self._private(conn, msg)
        elif t == T_ROOM_CREATE:
            self._room_create(conn, msg)
        elif t == T_ROOM_JOIN:
            self._room_join(conn, msg)
        elif t == T_ROOM_LEAVE:
            self._room_leave(conn, msg)
        elif t == T_ROOM_LIST:
            conn.send({"type": T_ROOM_LIST, "rooms": list(self.rooms.keys())})
        elif t == T_ROOM_MSG:
            self._room_msg(conn, msg)
        elif t == T_ADMIN_BAN:
            self._admin_ban(conn, msg)
        elif t == T_ADMIN_UNBAN:
            self._admin_unban(conn, msg)
        elif t == T_USERS:
            self._send_users(conn)
        elif t == T_CENSOR:
            self._set_censor(conn, msg)
        elif t == T_BYE:
            self._disconnect(conn)

    # ---------- Регистрация / вход ----------
    def _register(self, conn, msg):
        login = (msg.get("login") or "").strip()
        password = msg.get("password") or ""
        if not login or not password:
            conn.send({"type": T_AUTH_ERR, "text": "Логин и пароль обязательны"})
            return
        with self.lock:
            if login in self.passwords or login in self.clients:
                conn.send({"type": T_AUTH_ERR, "text": "Логин уже занят"})
                return
            self.passwords[login] = password
        conn.send({"type": T_AUTH_OK, "text": "Регистрация успешна. Войдите."})

    def _login(self, conn, msg):
        login = (msg.get("login") or "").strip()
        password = msg.get("password") or ""

        with self.lock:
            if self._is_banned(login):
                conn.send({"type": T_AUTH_ERR, "text": "Вы забанены"})
                return
            if login == ADMIN_LOGIN:
                if password != ADMIN_PASSWORD:
                    conn.send({"type": T_AUTH_ERR, "text": "Неверный пароль администратора"})
                    return
                conn.is_admin = True
            else:
                if self.passwords.get(login) != password:
                    conn.send({"type": T_AUTH_ERR, "text": "Неверный логин или пароль"})
                    return
            conn.login = login
            self.clients[login] = conn

        conn.send({"type": T_AUTH_OK, "text": "Вы вошли как " + login})
        self._broadcast({"type": T_SYSTEM, "text": f"{login} присоединился к чату"})
        self._send_users_to_all()

    def _is_banned(self, login: str) -> bool:
        if login in self.permanent_banned:
            return True
        until = self.banned_until.get(login, 0)
        if until and until > time.time():
            return True
        if until and until <= time.time():
            self.banned_until.pop(login, None)
        return False

    # ---------- Чат ----------
    def _chat(self, conn, msg):
        text = msg.get("text", "")
        if not text:
            return
        clean, hit = self._censor_text(conn.login, text)
        self._broadcast({"type": T_CHAT, "from": conn.login, "text": clean})
        if hit:
            self._notify_admins_censor(conn.login, hit, text)

    def _private(self, conn, msg):
        to = msg.get("to")
        text = msg.get("text", "")
        if not to or to not in self.clients:
            conn.send({"type": T_SYSTEM, "text": "Пользователь не в сети"})
            return
        clean, hit = self._censor_text(conn.login, text)
        self.clients[to].send({"type": T_PRIVATE, "from": conn.login, "text": clean})
        conn.send({"type": T_PRIVATE, "from": conn.login, "to": to, "text": clean})
        if hit:
            self._notify_admins_censor(conn.login, hit, text)

    def _broadcast(self, obj, exclude=None):
        with self.lock:
            targets = list(self.clients.values())
        for c in targets:
            if exclude and c.login == exclude:
                continue
            c.send(obj)

    # ---------- Комнаты ----------
    def _room_create(self, conn, msg):
        room = (msg.get("room") or "").strip()
        if not room:
            return
        with self.lock:
            self.rooms.setdefault(room, set())
        self._broadcast({"type": T_ROOM_LIST, "rooms": list(self.rooms.keys())})
        conn.send({"type": T_SYSTEM, "text": f"Комната '{room}' создана"})

    def _room_join(self, conn, msg):
        room = msg.get("room")
        with self.lock:
            if room not in self.rooms:
                conn.send({"type": T_SYSTEM, "text": "Комнаты нет"})
                return
            self.rooms[room].add(conn.login)
        self._room_broadcast(room, {"type": T_ROOM_MSG, "room": room,
                                    "from": "system", "text": f"{conn.login} вошёл в комнату"})

    def _room_leave(self, conn, msg):
        room = msg.get("room")
        with self.lock:
            if room in self.rooms:
                self.rooms[room].discard(conn.login)
        self._room_broadcast(room, {"type": T_ROOM_MSG, "room": room,
                                    "from": "system", "text": f"{conn.login} покинул комнату"})

    def _room_msg(self, conn, msg):
        room = msg.get("room")
        text = msg.get("text", "")
        with self.lock:
            if room not in self.rooms or conn.login not in self.rooms[room]:
                conn.send({"type": T_SYSTEM, "text": "Вы не в этой комнате"})
                return
        clean, hit = self._censor_text(conn.login, text)
        self._room_broadcast(room, {"type": T_ROOM_MSG, "room": room,
                                    "from": conn.login, "text": clean})
        if hit:
            self._notify_admins_censor(conn.login, hit, text)

    def _room_broadcast(self, room, obj):
        with self.lock:
            members = list(self.rooms.get(room, []))
        for login in members:
            c = self.clients.get(login)
            if c:
                c.send(obj)

    # ---------- Админ ----------
    def _admin_ban(self, conn, msg):
        if not conn.is_admin:
            return
        to = msg.get("to")
        seconds = int(msg.get("seconds", 0))
        if not to:
            return
        with self.lock:
            if seconds <= 0:
                self.permanent_banned.add(to)
            else:
                self.banned_until[to] = time.time() + seconds
            target = self.clients.get(to)
        if target:
            target.send({"type": T_SYSTEM, "text": "Вы забанены администратором"})
            self._disconnect(target)
        self._send_users_to_all()

    def _admin_unban(self, conn, msg):
        if not conn.is_admin:
            return
        to = msg.get("to")
        with self.lock:
            self.permanent_banned.discard(to)
            self.banned_until.pop(to, None)
        self._send_users_to_all()

    def _send_users(self, conn):
        conn.send({"type": T_USERS, "users": self._users_snapshot()})

    def _send_users_to_all(self):
        obj = {"type": T_USERS, "users": self._users_snapshot()}
        self._broadcast(obj)

    def _users_snapshot(self):
        with self.lock:
            users = []
            for login in self.clients:
                banned = self._is_banned(login)
                users.append({"login": login, "banned": banned})
            return users

    # ---------- Цензура ----------
    def _set_censor(self, conn, msg):
        if not conn.is_admin:
            return
        words = msg.get("words", [])
        with self.lock:
            self.banned_words = set(w.strip().lower() for w in words if w.strip())
        conn.send({"type": T_SYSTEM, "text": "Список цензуры обновлён"})

    def _censor_text(self, login, text):
        hits = []
        result = text
        with self.lock:
            words = list(self.banned_words)
        for w in words:
            pattern = w.lower()
            if pattern and pattern in result.lower():
                hits.append(w)
                # заменяем все вхождения (без учёта регистра)
                result = _replace_ignore_case(result, w, "###")
        return result, hits

    def _notify_admins_censor(self, login, hits, original):
        obj = {"type": T_CENSOR_HIT, "login": login,
               "words": hits, "text": original}
        with self.lock:
            admins = [c for c in self.clients.values() if c.is_admin]
        for a in admins:
            a.send(obj)

    # ---------- Отключение ----------
    def _disconnect(self, conn: ClientConn):
        login = conn.login
        if not login:
            try:
                conn.sock.close()
            except OSError:
                pass
            return
        with self.lock:
            self.clients.pop(login, None)
            for members in self.rooms.values():
                members.discard(login)
        try:
            conn.sock.close()
        except OSError:
            pass
        self._broadcast({"type": T_SYSTEM, "text": f"{login} покинул чат"})
        self._send_users_to_all()

    def stop(self):
        self.running = False
        if self.server_sock:
            try:
                self.server_sock.close()
            except OSError:
                pass


def _replace_ignore_case(text: str, word: str, repl: str) -> str:
    import re
    return re.sub(re.escape(word), repl, text, flags=re.IGNORECASE)