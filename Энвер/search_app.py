import re
import os
import requests
from bs4 import BeautifulSoup
from urllib.parse import quote, urljoin, unquote

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/122.0 Safari/537.36"
}

# ---------- Поиск текста ----------

def search_google_text(query):
    url = f"https://www.google.com/search?q={quote(query)}&hl=ru"
    r = requests.get(url, headers=HEADERS, timeout=10)
    soup = BeautifulSoup(r.text, "html.parser")
    results = []
    for a in soup.select("a"):
        href = a.get("href")
        if href and href.startswith("/url?q="):
            link = unquote(href.split("/url?q=")[1].split("&")[0])
            title = a.get_text(" ", strip=True)
            if title:
                results.append({"title": title, "link": link, "source": "Google"})
    return results[:10]


def search_bing_text(query):
    url = f"https://www.bing.com/search?q={quote(query)}"
    r = requests.get(url, headers=HEADERS, timeout=10)
    soup = BeautifulSoup(r.text, "html.parser")
    results = []
    for li in soup.select("li.b_algo"):
        a = li.find("a")
        if a and a.get("href"):
            results.append({
                "title": a.get_text(" ", strip=True),
                "link": a["href"],
                "source": "Bing"
            })
    return results[:10]


def search_duckduckgo_text(query):
    url = f"https://html.duckduckgo.com/html/?q={quote(query)}"
    r = requests.get(url, headers=HEADERS, timeout=10)
    soup = BeautifulSoup(r.text, "html.parser")
    results = []
    for res in soup.select(".result"):
        a = res.select_one(".result__a")
        if a and a.get("href"):
            results.append({
                "title": a.get_text(" ", strip=True),
                "link": a["href"],
                "source": "DuckDuckGo"
            })
    return results[:10]


# ---------- Поиск изображений ----------

def search_google_images(query):
    url = f"https://www.google.com/search?tbm=isch&q={quote(query)}"
    r = requests.get(url, headers=HEADERS, timeout=10)
    soup = BeautifulSoup(r.text, "html.parser")
    images = []
    for img in soup.find_all("img"):
        src = img.get("src") or img.get("data-src")
        if src and src.startswith("http"):
            images.append({"url": src, "source": "Google"})
    return images[:10]


def search_bing_images(query):
    url = f"https://www.bing.com/images/search?q={quote(query)}"
    r = requests.get(url, headers=HEADERS, timeout=10)
    soup = BeautifulSoup(r.text, "html.parser")
    images = []
    for img in soup.select("img.mimg"):
        src = img.get("src") or img.get("data-src")
        if src and src.startswith("http"):
            images.append({"url": src, "source": "Bing"})
    return images[:10]


def search_duckduckgo_images(query):
    # Упрощённый вариант: берём превью через html-версию
    url = f"https://duckduckgo.com/?q={quote(query)}&iax=images&ia=images"
    r = requests.get(url, headers=HEADERS, timeout=10)
    soup = BeautifulSoup(r.text, "html.parser")
    images = []
    for img in soup.find_all("img"):
        src = img.get("src")
        if src and src.startswith("http"):
            images.append({"url": src, "source": "DuckDuckGo"})
    return images[:10]


# ---------- Универсальный запуск по нескольким системам ----------

TEXT_SEARCHERS = {
    "google": search_google_text,
    "bing": search_bing_text,
    "duckduckgo": search_duckduckgo_text,
}

IMAGE_SEARCHERS = {
    "google": search_google_images,
    "bing": search_bing_images,
    "duckduckgo": search_duckduckgo_images,
}


def multi_search_text(query, engines):
    all_results = []
    for engine in engines:
        func = TEXT_SEARCHERS.get(engine.lower())
        if not func:
            print(f"[!] Неизвестная система: {engine}")
            continue
        try:
            all_results.extend(func(query))
        except Exception as e:
            print(f"[!] Ошибка {engine}: {e}")
    return all_results


def multi_search_images(query, engines):
    all_images = []
    for engine in engines:
        func = IMAGE_SEARCHERS.get(engine.lower())
        if not func:
            print(f"[!] Неизвестная система: {engine}")
            continue
        try:
            all_images.extend(func(query))
        except Exception as e:
            print(f"[!] Ошибка {engine}: {e}")
    return all_images


def save_images(images, folder="images"):
    os.makedirs(folder, exist_ok=True)
    for i, item in enumerate(images, 1):
        try:
            r = requests.get(item["url"], headers=HEADERS, timeout=10)
            if r.status_code == 200 and r.content:
                ext = ".jpg"
                if ".png" in item["url"].lower():
                    ext = ".png"
                path = os.path.join(folder, f"img_{i}{ext}")
                with open(path, "wb") as f:
                    f.write(r.content)
                print(f"Сохранено: {path} ({item['source']})")
        except Exception as e:
            print(f"[!] Не скачано {item['url']}: {e}")


# ---------- CLI ----------

def main():
    print("=== Поиск в интернете ===")
    mode = input("Что ищем? (1 - текст, 2 - изображения): ").strip()

    engines_input = input("Поисковые системы (через запятую: google, bing, duckduckgo): ").strip()
    engines = [e.strip().lower() for e in engines_input.split(",") if e.strip()]

    query = input("Введите запрос: ").strip()

    if mode == "1":
        results = multi_search_text(query, engines)
        print(f"\nНайдено результатов: {len(results)}")
        for i, res in enumerate(results, 1):
            print(f"\n{i}. [{res['source']}] {res['title']}")
            print(f"   {res['link']}")
    elif mode == "2":
        images = multi_search_images(query, engines)
        print(f"\nНайдено изображений: {len(images)}")
        save_images(images)
    else:
        print("Неверный режим.")


if __name__ == "__main__":
    main()