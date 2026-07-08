# SearchPhone_Kant

**SearchPhone_Kant** es una herramienta OSINT de terminal para recopilar información pública asociada a un número de teléfono mediante múltiples fuentes en paralelo.

Desarrollada en Python 3 con énfasis en modularidad, concurrencia y presentación visual clara.

---

## Características

- **Validación local** — Usa `phonenumbers` para validar, formatear (E.164, nacional, internacional) y obtener región, carrier, zona horaria y tipo de línea.
- **API Numverify** — Consulta el carrier y ubicación precisa (requiere API key gratuita en [apilayer.net](https://apilayer.net)).
- **Búsqueda en DuckDuckGo** — Resultados reales mediante la librería `ddgs` (estable, sin bloqueos).
- **Búsqueda en Google y Bing** — Scraping con selectores CSS de fallback múltiple.
- **Búsqueda en GitHub** — Detecta si el número aparece expuesto en repositorios públicos (API con fallback code → repo search).
- **Búsqueda en Reddit** — Escanea hilos y comentarios vía old.reddit.com + JSON API.
- **Reportes automáticos** — Exporta resultados a JSON y PDF (vía `reportlab`) en la carpeta `reports/`.
- **Interfaz Rich** — Tablas coloreadas por fuente, spinner de progreso, banner ASCII.
- **Concurrencia real** — Todas las fuentes se ejecutan en paralelo via `ThreadPoolExecutor`.
- **CLI directo** — Soporta argumentos `-n`, `--no-pdf`, `--no-json`, `--verbose`.
- **Logging** — Archivo rotativo en `logs/searchphone.log`.
- **Cross-platform** — Funciona en Linux, macOS y Windows.

---

## Instalación

### Requisitos

- Python 3.10+
- pip

### Pasos

```bash
# Clonar el repositorio
git clone https://github.com/tu-usuario/SearchPhone_Kant.git
cd SearchPhone_Kant

# Crear y activar entorno virtual
python3 -m venv venv
source venv/bin/activate   # Linux/macOS
# .\venv\Scripts\activate  # Windows

# Instalar dependencias
pip install -r requirements.txt

# (Opcional) Configurar API keys
cp .env.example .env
# Editar .env con tus claves
```

---

## Uso

### Modo interactivo

```bash
python searchphone.py
```

### Modo directo (recomendado para scripting)

```bash
python searchphone.py -n "+521234567890"
python searchphone.py -n "+34600123456" --no-pdf
python searchphone.py -n "+12024561111" --verbose
```

### Opciones disponibles

| Argumento | Descripción |
|---|---|
| `-h`, `--help` | Muestra la ayuda |
| `-n NUMBER`, `--number NUMBER` | Número telefónico con código de país |
| `--no-pdf` | Omite la generación del reporte PDF |
| `--no-json` | Omite la generación del reporte JSON |
| `--verbose` | Activa logs detallados en consola |

---

## Ejemplo de salida

```
$ python searchphone.py -n "+12024561111"

    Validacion y datos locales (phonenumbers)
┌────────────────┬──────────────────┐
│ E.164          │ +12024561111     │
│ Nacional       │ (202) 456-1111   │
│ Internacional  │ +1 202-456-1111  │
│ Region (ISO)   │ US               │
│ Ubicacion      │ Washington D.C.  │
│ Zona Horaria   │ America/New_York │
│ Tipo Linea     │ Fijo (Solo VoIP) │
└────────────────┴──────────────────┘

    DuckDuckGo — 10 resultados
┌────┬────────────────────────┬──────────────────────────┐
│ #  │ Titulo                 │ URL                      │
├────┼────────────────────────┼──────────────────────────┤
│ 1  │ 1 scam report for      │ https://scamnumbers.info │
│    │ +12024561111           │                          │
│ 2  │ Who calls from         │ https://www.tellows.com  │
│    │ 12024561111 USA        │                          │
│ 3  │ White House Comments   │ https://x.com/12024561111│
│    │ (@12024561111)         │                          │
└────┴────────────────────────┴──────────────────────────┘

[+] Reportes generados:
  JSON: reports/searchphone_20260708_095807.json
  PDF:  reports/searchphone_20260708_095807.pdf
```

---

## Estructura del proyecto

```
SearchPhone_Kant/
├── searchphone.py              # Orquestador principal
├── requirements.txt            # Dependencias
├── .env.example                # Plantilla de configuracion
├── .gitignore
├── README.md
│
└── modules/
    ├── __init__.py
    ├── validator.py            # Validacion con phonenumbers
    ├── numverify.py            # API Numverify
    ├── searchengines.py        # Google, Bing, DuckDuckGo
    ├── github_search.py        # GitHub API
    ├── reddit_search.py        # Reddit search
    ├── reporter.py             # Exportacion JSON + PDF
    ├── config.py               # Carga de configuracion
    ├── logger.py               # Logging rotativo
    └── ui.py                   # Interfaz Rich
```

---

## Configuración de API keys

Copia `.env.example` a `.env` y completa las claves:

```env
# Numverify (https://apilayer.net) — opcional
NUMVERIFY_API_KEY=tu_key_aqui

# GitHub token (https://github.com/settings/tokens) — opcional
GITHUB_TOKEN=tu_token_aqui
```

Sin API keys la herramienta sigue funcionando, aunque Numverify y GitHub code search quedarán deshabilitados.

---

## Licencia

MIT © Kant

---

## Advertencia

Esta herramienta está diseñada exclusivamente para fines educativos y de investigación de seguridad. El usuario es responsable del uso que haga de la misma. No utilices esta herramienta para acosar, estafar o violar la privacidad de terceros.
