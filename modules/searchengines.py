import requests
from bs4 import BeautifulSoup
from urllib.parse import quote_plus
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout
from modules.logger import get_logger

logger = get_logger()

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/125.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "es-ES,es;q=0.9,en;q=0.8",
}

TIMEOUT = 12


def _safe_request(url, source_name):
    try:
        resp = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
        resp.raise_for_status()
        return resp
    except requests.exceptions.Timeout:
        logger.warning("%s: timeout", source_name)
    except requests.exceptions.ConnectionError:
        logger.warning("%s: error de conexion", source_name)
    except requests.exceptions.HTTPError as e:
        logger.warning("%s: HTTP %s", source_name, e.response.status_code)
    return None


def _safe_soup(url, source_name):
    resp = _safe_request(url, source_name)
    if resp is None:
        return None
    try:
        return BeautifulSoup(resp.text, "html.parser")
    except Exception as e:
        logger.error("%s: error al parsear HTML - %s", source_name, e)
        return None


def _extract_text(el):
    return el.get_text(strip=True) if el else ""


GOOGLE_SELECTORS = [
    "div.g",
    "div[data-hveid]",
    "div.Gx5Zad",
    "div.tF2Cxc",
    "div[jscontroller]",
]


def _extract_google(soup):
    results = []
    seen = set()
    for selector in GOOGLE_SELECTORS:
        for container in soup.select(selector):
            a_tag = container.find("a", href=True)
            if not a_tag or not a_tag["href"].startswith("http"):
                continue
            href = a_tag["href"]
            if href in seen:
                continue
            seen.add(href)
            title = _extract_text(a_tag)
            snippet_el = container.find(
                "div", class_=["VwiC3b", "lEBKkf", "st", "BNeawe", "s3v9rd"]
            ) or container.find("span", class_=["aCOpRe"])
            snippet = _extract_text(snippet_el)
            results.append({"titulo": title[:150], "url": href, "snippet": snippet[:250]})
        if results:
            break
    return results[:10]


BING_SELECTORS = ["li.b_algo", "li.b_algoSlider", ".b_algo"]


def _extract_bing(soup):
    results = []
    seen = set()
    for selector in BING_SELECTORS:
        for li in soup.select(selector):
            a_tag = li.find("a", href=True)
            if not a_tag or not a_tag["href"].startswith("http"):
                continue
            href = a_tag["href"]
            if href in seen:
                continue
            seen.add(href)
            title = _extract_text(a_tag)
            snippet_el = li.find("p", class_="b_lineclamp2") or li.find(
                "div", class_="b_caption"
            ) or li.find("div", class_="b_snippet")
            snippet = _extract_text(snippet_el)
            results.append({"titulo": title[:150], "url": href, "snippet": snippet[:250]})
        if results:
            break
    return results[:10]


def _search_fallback(engine_name, url_builder, extractor, query):
    q = quote_plus(query)
    url = url_builder(q)
    soup = _safe_soup(url, engine_name)
    if soup is None:
        return {"engine": engine_name, "error": f"{engine_name}: no se pudo acceder", "resultados": []}
    try:
        resultados = extractor(soup)
        if not resultados:
            return {"engine": engine_name, "resultados": [], "total": 0}
        logger.info("%s: %d resultados", engine_name, len(resultados))
        return {"engine": engine_name, "resultados": resultados, "total": len(resultados)}
    except Exception as e:
        logger.error("%s: error al parsear - %s", engine_name, e)
        return {"engine": engine_name, "error": f"{engine_name}: error - {e}", "resultados": []}


def search_google(query):
    return _search_fallback(
        "Google",
        lambda q: f"https://www.google.com/search?q={q}&hl=es",
        _extract_google,
        query,
    )


def search_bing(query):
    return _search_fallback(
        "Bing",
        lambda q: f"https://www.bing.com/search?q={q}&setlang=es",
        _extract_bing,
        query,
    )


def search_duckduckgo(query):
    results = []
    try:
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            try:
                from ddgs import DDGS
            except ImportError:
                from duckduckgo_search import DDGS
        with DDGS() as ddgs:
            for i, r in enumerate(ddgs.text(query, max_results=10)):
                results.append({
                    "titulo": (r.get("title") or "")[:150],
                    "url": r.get("href") or r.get("link", ""),
                    "snippet": (r.get("body") or r.get("snippet", ""))[:250],
                })
        if results:
            logger.info("DuckDuckGo: %d resultados (via duckduckgo_search)", len(results))
            return {"engine": "DuckDuckGo", "resultados": results, "total": len(results)}
    except ImportError:
        logger.warning("DuckDuckGo: duckduckgo_search no instalado, usando fallback HTML")
    except Exception as e:
        logger.warning("DuckDuckGo: error con duckduckgo_search - %s, usando fallback HTML", e)

    return _search_fallback(
        "DuckDuckGo",
        lambda q: f"https://html.duckduckgo.com/html/?q={q}",
        _extract_fallback_ddg,
        query,
    )


def _extract_fallback_ddg(soup):
    results = []
    seen = set()
    for sel in ["article[data-testid='result']", ".result", ".web-result"]:
        for article in soup.select(sel):
            a_tag = article.find("a", href=True)
            if not a_tag:
                continue
            href = a_tag.get("href", "")
            if href.startswith("//"):
                href = "https:" + href
            if not href.startswith("http"):
                continue
            if href in seen:
                continue
            seen.add(href)
            title = _extract_text(a_tag)
            snippet_el = article.find(
                "div", class_=["result__snippet", "Ogdw-Y6o2c", "snippet"]
            ) or article.find("div", class_="result__body")
            snippet = _extract_text(snippet_el)
            results.append({"titulo": title[:150], "url": href, "snippet": snippet[:250]})
        if results:
            break
    return results[:10]


def search_all(query):
    engines = {
        "google": search_google,
        "bing": search_bing,
        "duckduckgo": search_duckduckgo,
    }
    results = {}

    with ThreadPoolExecutor(max_workers=len(engines)) as pool:
        futures = {pool.submit(func, query): name for name, func in engines.items()}

        for future in futures:
            name = futures[future]
            try:
                results[name] = future.result(timeout=20)
            except FutureTimeout:
                logger.error("%s: timeout en pool interno", name)
                results[name] = {"engine": name.capitalize(), "error": f"{name}: timeout", "resultados": []}
            except Exception as e:
                logger.error("%s: error inesperado - %s", name, e)
                results[name] = {"engine": name.capitalize(), "error": f"{name}: {e}", "resultados": []}

    return results
