import os
import json
import requests
from email.message import EmailMessage
import smtplib

# ============================================================
#  ЗАДАНИЯ 1–2. Погода через OpenWeatherMap
# ============================================================

OWM_API_KEY = "ВАШ_КЛЮЧ_OPENWEATHERMAP"
OWM_CURRENT_URL = "https://api.openweathermap.org/data/2.5/weather"
OWM_FORECAST_URL = "https://api.openweathermap.org/data/2.5/forecast"


def get_current_weather(city: str, api_key: str) -> dict:
    params = {"q": city, "appid": api_key, "units": "metric", "lang": "ru"}
    r = requests.get(OWM_CURRENT_URL, params=params, timeout=10)
    r.raise_for_status()
    return r.json()


def get_weather_forecast(city: str, api_key: str) -> list:
    """Возвращает по одному прогнозу на каждый из 7 дней (берём полдень)."""
    params = {"q": city, "appid": api_key, "units": "metric", "lang": "ru"}
    r = requests.get(OWM_FORECAST_URL, params=params, timeout=10)
    r.raise_for_status()
    data = r.json()

    # Группируем по дате
    by_date = {}
    for item in data.get("list", []):
        date = item["dt_txt"].split(" ")[0]
        by_date.setdefault(date, []).append(item)

    forecast = []
    for date in sorted(by_date.keys())[:7]:
        # выбираем запись, ближайшую к 12:00
        day_items = by_date[date]
        midday = min(day_items, key=lambda x: abs(int(x["dt_txt"][11:13]) - 12))
        forecast.append({
            "date": date,
            "temp": midday["main"]["temp"],
            "feels_like": midday["main"]["feels_like"],
            "description": midday["weather"][0]["description"],
            "humidity": midday["main"]["humidity"],
            "wind": midday["wind"]["speed"],
        })
    return forecast


def show_current_weather(data: dict):
    print("\n=== Погода на сегодня ===")
    print(f"Город: {data['name']}")
    print(f"Температура: {data['main']['temp']:.1f} °C "
          f"(ощущается как {data['main']['feels_like']:.1f} °C)")
    print(f"Описание: {data['weather'][0]['description']}")
    print(f"Влажность: {data['main']['humidity']}%")
    print(f"Ветер: {data['wind']['speed']} м/с")


def show_forecast(forecast: list):
    print("\n=== Прогноз на 7 дней ===")
    for day in forecast:
        print(f"{day['date']}: {day['temp']:.1f} °C, "
              f"{day['description']}, влажность {day['humidity']}%, "
              f"ветер {day['wind']} м/с")


def task_weather():
    city = input("Введите город: ").strip()
    try:
        current = get_current_weather(city, OWM_API_KEY)
        show_current_weather(current)

        forecast = get_weather_forecast(city, OWM_API_KEY)
        show_forecast(forecast)
    except requests.HTTPError as e:
        print(f"[!] Ошибка API погоды: {e}")
    except Exception as e:
        print(f"[!] Ошибка: {e}")


# ============================================================
#  ЗАДАНИЯ 3–4. Поиск фильма через OMDb + отправка письма
# ============================================================

OMDB_API_KEY = "ВАШ_КЛЮЧ_OMDB"
OMDB_URL = "http://www.omdbapi.com/"


def search_movie(title: str, api_key: str) -> dict:
    params = {"t": title, "apikey": api_key, "plot": "full", "r": "json"}
    r = requests.get(OMDB_URL, params=params, timeout=10)
    r.raise_for_status()
    data = r.json()
    if data.get("Response") == "False":
        raise ValueError(data.get("Error", "Фильм не найден"))
    return data


def show_movie(movie: dict):
    print("\n=== Информация о фильме ===")
    print(f"Название: {movie.get('Title')}")
    print(f"Год: {movie.get('Year')}")
    print(f"Режиссёр: {movie.get('Director')}")
    print(f"Актёры: {movie.get('Actors')}")
    print(f"Жанр: {movie.get('Genre')}")
    print(f"Рейтинг IMDb: {movie.get('imdbRating')}")
    print(f"Сюжет: {movie.get('Plot')}")


def save_movie_to_file(movie: dict, filename="movie_result.json") -> str:
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(movie, f, ensure_ascii=False, indent=2)
    return filename


def send_email_with_attachment(
    smtp_server: str,
    smtp_port: int,
    sender: str,
    password: str,
    recipient: str,
    subject: str,
    body: str,
    attachment_path: str,
):
    msg = EmailMessage()
    msg["From"] = sender
    msg["To"] = recipient
    msg["Subject"] = subject
    msg.set_content(body)

    with open(attachment_path, "rb") as f:
        file_data = f.read()
        file_name = os.path.basename(attachment_path)

    msg.add_attachment(
        file_data,
        maintype="application",
        subtype="json",
        filename=file_name,
    )

    with smtplib.SMTP(smtp_server, smtp_port) as server:
        server.starttls()
        server.login(sender, password)
        server.send_message(msg)

    print(f"[+] Письмо отправлено на {recipient}")


def task_movie_and_email():
    title = input("Введите название фильма: ").strip()
    try:
        movie = search_movie(title, OMDB_API_KEY)
        show_movie(movie)

        file_path = save_movie_to_file(movie)
        print(f"[+] Результат сохранён в {file_path}")

        send_choice = input("\nОтправить письмо с результатами? (y/n): ").strip().lower()
        if send_choice != "y":
            return

        smtp_server = input("SMTP-сервер (например, smtp.gmail.com): ").strip()
        smtp_port = int(input("SMTP-порт (например, 587): ").strip())
        sender = input("Ваш e-mail: ").strip()
        password = input("Пароль (или app-пароль): ").strip()
        recipient = input("E-mail получателя: ").strip()
        subject = input("Тема письма: ").strip()
        body = input("Текст письма: ").strip()

        send_email_with_attachment(
            smtp_server, smtp_port, sender, password,
            recipient, subject, body, file_path
        )
    except ValueError as e:
        print(f"[!] {e}")
    except requests.HTTPError as e:
        print(f"[!] Ошибка OMDb API: {e}")
    except smtplib.SMTPException as e:
        print(f"[!] Ошибка SMTP: {e}")
    except Exception as e:
        print(f"[!] Ошибка: {e}")


# ============================================================
#  МЕНЮ
# ============================================================

def main():
    print("=== Модуль 5. Часть 2 ===")
    print("1 - Погода (Задания 1-2)")
    print("2 - Фильм + e-mail (Задания 3-4)")
    choice = input("Выбор: ").strip()

    if choice == "1":
        task_weather()
    elif choice == "2":
        task_movie_and_email()
    else:
        print("Неверный выбор.")


if __name__ == "__main__":
    main()