import requests
import time
from modules.config import load_config
from modules.logger import get_logger

GITHUB_API = "https://api.github.com"
HEADERS = {
    "Accept": "application/vnd.github.v3+json",
    "User-Agent": "SearchPhone-OSINT/1.0",
}
logger = get_logger()


def _clean_number(phone_number):
    return phone_number.lstrip("+").replace(" ", "").replace("-", "").replace("(", "").replace(")", "")


def _search_endpoint(endpoint, params, headers):
    url = f"{GITHUB_API}/{endpoint}"
    resp = requests.get(url, params=params, headers=headers, timeout=15)
    resp.raise_for_status()
    return resp.json()


def search_github(phone_number, token=None):
    if not token:
        cfg = load_config()
        token = cfg.get("github_token", "")

    clean = _clean_number(phone_number)
    query = f'"{clean}"'

    headers = HEADERS.copy()
    if token:
        headers["Authorization"] = f"token {token}"

    resultado_final = None

    resultado_final = _try_code_search(query, headers)
    if resultado_final:
        return resultado_final

    resultado_final = _try_repo_search(query, headers)
    if resultado_final:
        return resultado_final

    return {"resultados": [], "total": 0, "mensaje": "No se encontraron resultados en GitHub"}


def _try_code_search(query, headers):
    try:
        params = {"q": query, "per_page": 10}
        data = _search_endpoint("search/code", params, headers)
        items = data.get("items", [])
        if not items:
            return None

        results = []
        for item in items[:10]:
            repo = item.get("repository", {})
            results.append({
                "archivo": item.get("name"),
                "ruta": item.get("path"),
                "url": item.get("html_url"),
                "repo": repo.get("full_name"),
                "repo_url": repo.get("html_url"),
            })

        logger.info("GitHub code search: %d resultados", len(results))
        return {"resultados": results, "total": data.get("total_count", len(results)), "fuente": "code_search"}

    except requests.exceptions.HTTPError as e:
        code = e.response.status_code
        if code == 401:
            logger.info("GitHub code search: 401 (sin token), intentando repo_search como fallback")
        elif code == 403:
            reset_ts = int(e.response.headers.get("X-RateLimit-Reset", 0))
            wait = max(0, reset_ts - time.time())
            if not headers.get("Authorization"):
                logger.info("GitHub code search: 403 sin token, intentando repo_search como fallback")
            else:
                logger.warning("GitHub: rate limit, reset en %.0fs", wait)
        elif code == 422:
            logger.info("GitHub code search: 422, intentando repo_search")
        else:
            logger.warning("GitHub code search: HTTP %s", code)
        return None

    except requests.exceptions.Timeout:
        logger.error("GitHub code search: timeout")
        return {"error": "GitHub: tiempo de espera agotado", "resultados": []}
    except requests.exceptions.ConnectionError:
        logger.error("GitHub code search: error de conexion")
        return {"error": "GitHub: error de conexion", "resultados": []}
    except (ValueError, KeyError) as e:
        logger.error("GitHub code search: error al procesar - %s", e)
        return None


def _try_repo_search(query, headers):
    try:
        params = {"q": query, "per_page": 10, "sort": "updated"}
        data = _search_endpoint("search/repositories", params, headers)
        items = data.get("items", [])
        if not items:
            return None

        results = []
        for item in items[:10]:
            results.append({
                "archivo": "README / repo listing",
                "ruta": item.get("full_name", ""),
                "url": item.get("html_url"),
                "repo": item.get("full_name"),
                "repo_url": item.get("html_url"),
                "descripcion": (item.get("description") or "")[:200],
            })

        logger.info("GitHub repo search: %d resultados", len(results))
        return {"resultados": results, "total": data.get("total_count", len(results)), "fuente": "repo_search"}

    except requests.exceptions.HTTPError as e:
        code = e.response.status_code
        logger.warning("GitHub repo search: HTTP %s", code)
        if code == 403:
            reset_ts = int(e.response.headers.get("X-RateLimit-Reset", 0))
            wait = max(0, reset_ts - time.time())
            return {"error": f"GitHub API: limite de tasa. Se restablece en {wait:.0f}s. Usa GITHUB_TOKEN en .env", "resultados": []}
        return {"error": f"GitHub: HTTP {code}", "resultados": []}

    except requests.exceptions.Timeout:
        return {"error": "GitHub: tiempo de espera agotado", "resultados": []}
    except requests.exceptions.ConnectionError:
        return {"error": "GitHub: error de conexion", "resultados": []}
    except (ValueError, KeyError) as e:
        logger.error("GitHub repo search: error al procesar - %s", e)
        return None
