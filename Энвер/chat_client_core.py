import socket
import threading
from protocol import encode, decode

class ClientCore:
    def __init__(self, on_message=None, on_status=None):
        self.on_message = on_message
        self.on_status = on_status
        self.sock = None
        self.running = False
        self.lock = threading.Lock()

    def connect(self, host, port) -> bool:
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.connect((host, port))
            self.running = True
            threading.Thread(target=self._recv_loop, daemon=True).start()
            if self.on_status:
                self.on_status("Подключено")
            return True
        except OSError as e:
            if self.on_status:
                self.on_status(f"Ошибка подключения: {e}")
            return False

    def send(self, obj: dict):
        if not self.sock:
            return
        try:
            with self.lock:
                self.sock.sendall(encode(obj))
        except OSError:
            pass

    def _recv_loop(self):
        buf = b""
        try:
            while self.running:
                data = self.sock.recv(4096)
                if not data:
                    break
                buf += data
                while b"\n" in buf:
                    line, buf = buf.split(b"\n", 1)
                    if line.strip() and self.on_message:
                        self.on_message(decode(line))
        except OSError:
            pass
        finally:
            self.disconnect()

    def disconnect(self):
        self.running = False
        if self.sock:
            try:
                self.sock.close()
            except OSError:
                pass
            self.sock = None
        if self.on_status:
            self.on_status("Отключено")