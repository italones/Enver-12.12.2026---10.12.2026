import socket
import threading
from phrases import random_phrase


class ClientCore:
    def __init__(self, on_message=None, on_status=None, on_disconnect=None):
        self.on_message = on_message
        self.on_status = on_status
        self.on_disconnect = on_disconnect

        self._sock = None
        self._running = False
        self._thread = None

    def connect(self, host: str, port: int) -> bool:
        try:
            self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self._sock.connect((host, port))
            self._running = True
            self._thread = threading.Thread(target=self._recv_loop, daemon=True)
            self._thread.start()
            if self.on_status:
                self.on_status(f"Подключено к {host}:{port}")
            return True
        except OSError as e:
            if self.on_status:
                self.on_status(f"Ошибка подключения: {e}")
            return False

    def _recv_loop(self):
        while self._running and self._sock:
            try:
                data = self._sock.recv(4096)
                if not data:
                    break
                text = data.decode("utf-8")
                if self.on_message:
                    self.on_message(text)
                if text.strip().lower() == "bye":
                    break
            except OSError:
                break

        self.disconnect()
        if self.on_disconnect:
            self.on_disconnect()

    def send_message(self, text: str):
        if not self._sock:
            return
        try:
            self._sock.sendall(text.encode("utf-8"))
        except OSError:
            pass
        if text.strip().lower() == "bye":
            self.disconnect()

    def send_auto_phrase(self):
        self.send_message(random_phrase())

    def disconnect(self):
        self._running = False
        if self._sock:
            try:
                self._sock.close()
            except OSError:
                pass
            self._sock = None