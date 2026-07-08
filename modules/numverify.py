import requests
from modules.config import load_config
from modules.logger import get_logger

NUMVERIFY_URL = "http://apilayer.net/api/validate"
logger = get_logger()


def query_numverify(phone_number):
    cfg = load_config()
    api_key = cfg.get("numverify_api_key", "")

    if not api_key:
        msg = "API Key de Numverify no configurada. Crea un archivo .env con NUMVERIFY_API_KEY=tu_key o config.json"
        logger.warning(msg)
        return {"error": msg}

    params = {
        "access_key": api_key,
        "number": phone_number,
        "format": 1,
    }

    try:
        resp = requests.get(NUMVERIFY_URL, params=params, timeout=15)
        resp.raise_for_status()
        data = resp.json()

        if not data.get("valid"):
            err_info = data.get("error", {}).get("info", "Numero no valido segun Numverify")
            logger.warning("Numverify: %s", err_info)
            return {"error": err_info}

        line_type_map = {
            "fixed line": "Fijo (PSTN)",
            "mobile": "Movil",
            "voip": "VoIP",
            "toll free": "Gratuito (Toll-free)",
            "premium rate": "Premium rate",
            "shared cost": "Compartido",
            "personal number": "Personal Number",
            "pager": "Pagina (Pager)",
            "voicemail": "Voicemail",
        }
        raw_type = (data.get("line_type") or "").lower()
        line_type = line_type_map.get(raw_type, data.get("line_type", "No disponible"))

        result = {
            "valido": data.get("valid"),
            "numero_local": data.get("local_format"),
            "numero_internacional": data.get("international_format"),
            "prefijo_pais": data.get("country_prefix"),
            "codigo_pais": data.get("country_code"),
            "nombre_pais": data.get("country_name"),
            "localizacion": data.get("location"),
            "carrier": data.get("carrier"),
            "tipo_linea": line_type,
        }
        logger.info("Numverify: consulta exitosa para %s", phone_number)
        return result

    except requests.exceptions.Timeout:
        logger.error("Numverify: timeout")
        return {"error": "Numverify: tiempo de espera agotado"}
    except requests.exceptions.ConnectionError:
        logger.error("Numverify: error de conexion")
        return {"error": "Numverify: error de conexion"}
    except requests.exceptions.HTTPError as e:
        logger.error("Numverify: HTTP %s", e.response.status_code)
        return {"error": f"Numverify: HTTP {e.response.status_code}"}
    except (ValueError, KeyError) as e:
        logger.error("Numverify: error al procesar respuesta - %s", e)
        return {"error": f"Numverify: error al procesar respuesta - {e}"}
