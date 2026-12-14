import json

# Типы сообщений (JSON-объекты вида {"type": ..., ...})
T_REGISTER = "register"       # клиент -> сервер: логин, пароль
T_LOGIN = "login"             # клиент -> сервер: логин, пароль
T_AUTH_OK = "auth_ok"
T_AUTH_ERR = "auth_err"
T_CHAT = "chat"               # общее сообщение
T_PRIVATE = "private"         # личное сообщение: to, text
T_ROOM_CREATE = "room_create"
T_ROOM_JOIN = "room_join"
T_ROOM_LEAVE = "room_leave"
T_ROOM_LIST = "room_list"
T_ROOM_MSG = "room_msg"       # сообщение в комнату: room, text
T_ADMIN_BAN = "admin_ban"     # to, seconds (0 = навсегда)
T_ADMIN_UNBAN = "admin_unban"
T_USERS = "users"             # список пользователей
T_CENSOR = "censor"           # клиент -> сервер: список запрещённых слов (админ)
T_CENSOR_HIT = "censor_hit"   # сервер -> админ: логин, слово, текст
T_SYSTEM = "system"           # системное уведомление
T_BYE = "bye"


def encode(obj: dict) -> bytes:
    return (json.dumps(obj, ensure_ascii=False) + "\n").encode("utf-8")


def decode(line: bytes) -> dict:
    return json.loads(line.decode("utf-8"))