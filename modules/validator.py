import phonenumbers
from phonenumbers import carrier, geocoder, timezone


def validate_and_enrich(phone_input):
    try:
        parsed = phonenumbers.parse(phone_input, None)
    except phonenumbers.NumberParseException as e:
        return {"error": f"Error al analizar el numero: {e}", "valid": False}

    if not phonenumbers.is_valid_number(parsed):
        return {"error": "Numero invalido para la region detectada", "valid": False}

    national = phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.NATIONAL)
    international = phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.INTERNATIONAL)
    e164 = phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)

    country_code = parsed.country_code
    region_code = phonenumbers.region_code_for_number(parsed)
    geo = geocoder.description_for_number(parsed, "es")
    geo_en = geocoder.description_for_number(parsed, "en")
    tz = timezone.time_zones_for_number(parsed)
    carrier_name = carrier.name_for_number(parsed, "es")
    if not carrier_name:
        carrier_name = carrier.name_for_number(parsed, "en")

    number_type = phonenumbers.number_type(parsed)
    type_map = {
        0: "Fijo (PSTN)",
        1: "Movil",
        2: "Fijo (Solo VoIP)",
        3: "Servicio gratuito (Toll-free)",
        4: "Premium rate",
        5: "Compartido (Shared cost)",
        6: "VoIP",
        7: "Personal Number",
        8: "Pagina (Pager)",
        9: "Universal Access Number",
        10: "Voicemail",
        27: "Emergencia",
    }
    line_type = type_map.get(number_type, f"Desconocido ({number_type})")

    return {
        "valid": True,
        "nacional": national,
        "internacional": international,
        "e164": e164,
        "codigo_pais": f"+{country_code}",
        "region": region_code,
        "ubicacion_es": geo,
        "ubicacion_en": geo_en,
        "zonas_horarias": ", ".join(tz) if tz else "No disponible",
        "carrier": carrier_name if carrier_name else "No disponible",
        "tipo_linea": line_type,
    }
