import json, re, time
from urllib.parse import urljoin
import requests
from bs4 import BeautifulSoup

BASE = "https://www.russianfood.com"
SECTION_URL = "https://www.russianfood.com/recipes/bytype/?fid=3"  # поменяй на нужный раздел
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; SmartKoszykBot/1.0)", "Accept-Language": "ru-RU,ru;q=0.9"}

def main():
    resp = requests.get(SECTION_URL, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    seen, links = set(), []
    for a in soup.select('a[href*="/recipes/rec.php"]'):
        href = urljoin(BASE, a.get("href", ""))
        m = re.search(r"rid=(\d+)", href)
        if m and m.group(1) not in seen:
            seen.add(m.group(1))
            links.append((m.group(1), href))

    recipes = []
    for rid, url in links[:10]:  # берём первые 10 за запуск, чтобы не нагружать сайт
        try:
            r = requests.get(url, headers=HEADERS, timeout=15)
            r.raise_for_status()
            s = BeautifulSoup(r.text, "html.parser")
            title = (s.find("h1").get_text(" ", strip=True) if s.find("h1") else f"Рецепт {rid}")
            ings = [
                {"key": "rf_" + rid + f"_{i}", "raw": el.get_text(" ", strip=True), "qty": 1}
                for i, el in enumerate(s.select("table.ingr tr, .ingr tr, .ingredients li"))
                if el.get_text(" ", strip=True)
            ]
            steps = "\n".join(
                p.get_text(" ", strip=True)
                for p in s.select(".step_n p, .recipe_steps p, .instructions p")
                if p.get_text(" ", strip=True)
            )
            recipes.append({
                "id": f"rf_{rid}",
                "sourceUrl": url,
                "diets": ["all"],
                "title": {"ru": title, "pl": title, "en": title, "uk": title},
                "basePeople": 2,
                "ingredients": ings[:15],
                "steps": {"ru": steps, "pl": steps, "en": steps, "uk": steps},
            })
            time.sleep(1.5)
        except Exception as e:
            print("skip", rid, e)

    with open("recipes.json", "w", encoding="utf-8") as f:
        json.dump(recipes, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    main()
