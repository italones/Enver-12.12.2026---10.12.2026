import socket
import threading
from phrases import random_phrase


class ServerCore:
    """
    Сетевой слой сервера. Не знает ничего о Tkinter.
    Работает в отдельном потоке, события отдаёт через колбэки.
    """

    def __init__(self, on_message=None, on_status=None, on_disconnect=None):
        self.on_message = on_message          # (text: str) -> None
        self.on_status = on_status            # (text: str) -> None
        self.on_disconnect = on_disconnect    # () -> None

        self._server_sock = None
        self._client_sock = None
        self._running = False
        self._thread = None

    def start(self, host: str, port: int):
        if self._running:
            return
        self._server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._server_sock.bind((host, port))
        self._server_sock.listen(1)
        self._running = True
        self._thread = threading.Thread(target=self._accept_loop, daemon=True)
        self._thread.start()
        if self.on_status:
            self.on_status(f"Сервер запущен на {host}:{port}")

    def _accept_loop(self):
        try:
            self._client_sock, addr = self._server_sock.accept()
            if self.on_status:
                self.on_status(f"Клиент подключён: {addr}")
            self._recv_loop()
        except OSError:
            pass

    def _recv_loop(self):
        while self._running and self._client_sock:
            try:
                data = self._client_sock.recv(4096)
                if not data:
                    break
                text = data.decode("utf-8")
                if self.on_message:
                    self.on_message(text)
                if text.strip().lower() == "bye":
                    break
            except OSError:
                break

        self._close_client()
        if self.on_disconnect:
            self.on_disconnect()

    def send_message(self, text: str):
        if not self._client_sock:
            return
        try:
            self._client_sock.sendall(text.encode("utf-8"))
        except OSError:
            pass

    def send_auto_phrase(self):
        self.send_message(random_phrase())

    def _close_client(self):
        if self._client_sock:
            try:
                self._client_sock.close()
            except OSError:
                pass
            self._client_sock = None

    def stop(self):
        self._running = False
        self._close_client()
        if self._server_sock:
            try:
                self._server_sock.close()
            except OSError:
                pass
            self._server_sock = None
        if self.on_status:
            self.on_status("Сервер остановлен")