import requests
from bs4 import BeautifulSoup
from urllib.parse import quote_plus
import re
from modules.logger import get_logger

logger = get_logger()

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/125.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "es-ES,es;q=0.9",
}

TIMEOUT = 15


def _clean_number(phone_number):
    return phone_number.lstrip("+").replace(" ", "").replace("-", "").replace("(", "").replace(")", "")


def _parse_old_reddit(soup, seen_urls):
    posts = []
    for entry in soup.select("div.thing"):
        a_tag = entry.find("a", class_="search-title") or entry.find("a", class_="title")
        if not a_tag:
            continue

        href = a_tag.get("href", "")
        if href.startswith("/r/"):
            href = "https://old.reddit.com" + href

        if href in seen_urls:
            continue
        seen_urls.add(href)

        title = a_tag.get_text(strip=True)
        snippet_tag = entry.find("div", class_="search-result-body") or entry.find(
            "div", class_="usertext-body"
        )
        snippet = snippet_tag.get_text(strip=True)[:250] if snippet_tag else ""

        subreddit_tag = entry.find("a", class_="search-subreddit-link") or entry.find(
            "a", href=re.compile(r"^/r/")
        )
        subreddit = ""
        if subreddit_tag:
            sr_text = subreddit_tag.get_text(strip=True)
            m = re.search(r"r/\w+", sr_text)
            if m:
                subreddit = m.group()

        score_tag = entry.find("div", class_="search-score") or entry.find("div", class_="score")
        score = score_tag.get_text(strip=True) if score_tag else "?"

        posts.append({
            "titulo": title,
            "url": href,
            "snippet": snippet,
            "subreddit": subreddit,
            "puntuacion": score,
        })
    return posts


def _parse_json_api(data, seen_urls):
    posts = []
    children = data.get("data", {}).get("children", [])
    for child in children:
        cdata = child.get("data", {})
        href = "https://www.reddit.com" + cdata.get("permalink", "")
        if href in seen_urls:
            continue
        seen_urls.add(href)
        posts.append({
            "titulo": cdata.get("title", ""),
            "url": href,
            "snippet": (cdata.get("selftext") or "")[:250],
            "subreddit": "r/" + cdata.get("subreddit", ""),
            "puntuacion": str(cdata.get("score", "?")),
        })
    return posts


def search_reddit(phone_number):
    clean = _clean_number(phone_number)
    queries = [f'"{phone_number}"', f'"{clean}"', phone_number.replace("+", "").strip()]

    all_posts = []
    seen_urls = set()

    for q in queries:
        encoded = quote_plus(q)
        url = f"https://old.reddit.com/search?q={encoded}&sort=new&t=all"

        try:
            resp = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
            if resp.status_code != 200:
                continue

            soup = BeautifulSoup(resp.text, "html.parser")
            posts = _parse_old_reddit(soup, seen_urls)
            all_posts.extend(posts)

            if posts:
                logger.info("Reddit: %d resultados via old.reddit.com para query %s", len(posts), q)

        except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as e:
            logger.warning("Reddit: error con old.reddit.com - %s", e)
            continue
        except Exception as e:
            logger.warning("Reddit: error inesperado con old.reddit.com - %s", e)
            continue

    if not all_posts:
        try:
            logger.info("Reddit: intentando fallback con www.reddit.com/search.json")
            json_url = "https://www.reddit.com/search.json"
            params = {"q": phone_number, "sort": "new", "t": "all", "limit": 15}
            resp = requests.get(json_url, params=params, headers={
                "User-Agent": "SearchPhone-OSINT/1.0",
            }, timeout=TIMEOUT)
            if resp.status_code == 200:
                posts = _parse_json_api(resp.json(), seen_urls)
                all_posts.extend(posts)
                if posts:
                    logger.info("Reddit: %d resultados via JSON API", len(posts))
        except Exception as e:
            logger.warning("Reddit: fallback JSON fallo - %s", e)

    if not all_posts:
        logger.info("Reddit: sin resultados para %s", phone_number)
        return {"resultados": [], "total": 0, "mensaje": "No se encontraron menciones en Reddit"}

    return {"resultados": all_posts[:15], "total": len(all_posts[:15])}
