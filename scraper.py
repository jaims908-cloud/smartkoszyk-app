import json
import re
import time
from urllib.parse import urljoin
import requests
from bs4 import BeautifulSoup

BASE = "https://www.russianfood.com"
SECTIONS = [
    ("https://www.russianfood.com/recipes/bytype/?fid=3", ["balanced", "budget"]),
    ("https://www.russianfood.com/recipes/bytype/?fid=2", ["high_protein", "bulking"]),
    ("https://www.russianfood.com/recipes/bytype/?fid=4", ["budget", "bulking"]),
    ("https://www.russianfood.com/recipes/bytype/?fid=5", ["balanced", "high_protein"]),
    ("https://www.russianfood.com/recipes/bytype/?fid=6", ["vegetarian", "budget"]),
]
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept-Language": "ru-RU,ru;q=0.9,en;q=0.8",
}

ING_MAP = [
    ("картоф", "potatoes"),
    ("лук", "onion"),
    ("морков", "carrot"),
    ("помидор", "tomatoes"),
    ("томат", "tomatoes"),
    ("огур", "cucumber"),
    ("шампинь", "mushrooms_champignon"),
    ("гриб", "mushrooms_champignon"),
    ("кукуруз", "corn_canned"),
    ("банан", "bananas"),
    ("яблок", "apples"),
    ("молок", "milk"),
    ("масл", "butter"),
    ("яйц", "eggs_10"),
    ("творог", "twarog_sernikowy"),
    ("сыр", "cheese_gouda"),
    ("моцарел", "cheese_mozzarella"),
    ("сметан", "cream_18"),
    ("тунец", "tuna_can"),
    ("мёд", "honey_400"),
    ("мед", "honey_400"),
    ("броккол", "broccoli"),
]


def map_ingredient(raw: str) -> str:
    low = raw.lower()
    for needle, key in ING_MAP:
        if needle in low:
            return key
    slug = "rf_" + re.sub(r"[^a-zа-я0-9]+", "_", low).strip("_")[:20]
    return slug or "potatoes"


def parse_recipe_page(url: str, rid: str, diets: list[str]):
    resp = requests.get(url, headers=HEADERS, timeout=20)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    title_el = soup.select_one("h1.title, h1")
    title = title_el.get_text(" ", strip=True) if title_el else f"Рецепт {rid}"

    ingredients = []
    for row in soup.select("table.ingr tr, .ingr li, .ingredients li"):
        txt = row.get_text(" ", strip=True)
        if not txt:
            continue
        key = map_ingredient(txt)
        if not any(x["key"] == key for x in ingredients):
            ingredients.append({"key": key, "qty": 1})

    step_nodes = soup.select(".step_n, .instruction p, .recipe_step p")
    steps_txt = "\n".join(n.get_text(" ", strip=True) for n in step_nodes if n.get_text(" ", strip=True))
    if not steps_txt:
        steps_txt = url

    return {
        "id": f"rf_{rid}",
        "diets": diets + ["all"],
        "title": {"pl": title, "en": title, "uk": title, "ru": title},
        "basePeople": 2,
        "ingredients": ingredients[:8],
        "steps": {"pl": steps_txt, "en": steps_txt, "uk": steps_txt, "ru": steps_txt},
    }


def main():
    recipes = []
    seen = set()

    for sec_url, diets in SECTIONS:
        try:
            resp = requests.get(sec_url, headers=HEADERS, timeout=20)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "html.parser")
        except Exception as e:
            print(f"Section failed {sec_url}: {e}")
            continue

        links = []
        for a in soup.select('a[href*="/recipes/rec.php"]'):
            href = urljoin(BASE, a.get("href", ""))
            m = re.search(r"rid=(\d+)", href)
            if m and m.group(1) not in seen:
                seen.add(m.group(1))
                links.append((m.group(1), href))
            if len(links) >= 12:
                break

        for rid, href in links:
            try:
                recipes.append(parse_recipe_page(href, rid, diets))
                time.sleep(0.8)
            except Exception as e:
                print(f"Recipe failed {href}: {e}")

    if recipes:
        with open("recipes.json", "w", encoding="utf-8") as f:
            json.dump(recipes, f, ensure_ascii=False, indent=2)
    print(f"Saved {len(recipes)} recipes")


if __name__ == "__main__":
    main()
