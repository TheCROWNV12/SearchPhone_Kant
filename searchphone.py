#!/usr/bin/env python3

import sys
import time
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed

from modules import (
    validator,
    numverify,
    searchengines,
    github_search,
    reddit_search,
    reporter,
    ui,
)
from modules.config import load_config
from modules.logger import setup_logging, get_logger


__version__ = "1.0.0"


def parse_args():
    parser = argparse.ArgumentParser(
        description="SearchPhone — OSINT Telephone Search Tool",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Ejemplos:\n"
            "  searchphone.py -n +521234567890\n"
            "  searchphone.py -n +34600123456 --no-pdf\n"
            "  searchphone.py --verbose\n"
        ),
    )
    parser.add_argument("-n", "--number", help="Numero telefonico con codigo de pais (ej. +521234567890)")
    parser.add_argument("--no-pdf", action="store_true", help="Omitir generacion de PDF")
    parser.add_argument("--no-json", action="store_true", help="Omitir generacion de JSON")
    parser.add_argument("--verbose", action="store_true", help="Modo verbose (logs detallados)")
    parser.add_argument("-V", "--version", action="store_true", help="Mostrar version y salir")
    return parser.parse_args()


def run_phone_osint(phone_input, no_json=False, no_pdf=False):
    logger = get_logger()
    results = {}

    ui.show_info(f"Iniciando busqueda para: [bold white]{phone_input}[/bold white]")
    ui.show_separator()

    val_data = validator.validate_and_enrich(phone_input)
    results["validacion"] = val_data

    if "error" in val_data:
        ui.show_error(f"Numero invalido: {val_data['error']}")
        logger.warning("Numero invalido: %s", phone_input)
        return results

    ui.validation_table(val_data)
    ui.show_separator()

    tasks = {
        "numverify": (numverify.query_numverify, phone_input),
        "buscadores": (searchengines.search_all, phone_input),
        "github": (github_search.search_github, phone_input),
        "reddit": (reddit_search.search_reddit, phone_input),
    }

    ui.show_info("Ejecutando busquedas en paralelo...")
    logger.info("Iniciando %d tareas en paralelo para %s", len(tasks), phone_input)

    with ui.get_progress() as progress:
        task_ids = {}
        for name in tasks:
            task_ids[name] = progress.add_task(
                f"[cyan]{name.capitalize()}[/cyan]",
                total=100,
            )

        with ThreadPoolExecutor(max_workers=len(tasks)) as executor:
            future_map = {
                executor.submit(func, arg): name
                for name, (func, arg) in tasks.items()
            }

            completed_count = 0
            for future in as_completed(future_map):
                name = future_map[future]
                try:
                    results[name] = future.result()
                    logger.info("%s: completado exitosamente", name)
                except Exception as e:
                    results[name] = {"error": f"Error inesperado en {name}: {e}"}
                    logger.error("%s: error inesperado - %s", name, e)
                completed_count += 1
                for n in task_ids:
                    progress.update(
                        task_ids[n],
                        completed=int(100 * completed_count / len(tasks)),
                    )

    ui.show_success("Busquedas completadas.")
    ui.show_separator()

    ui.show_info("Resultados de Numverify:")
    ui.numverify_table(results.get("numverify", {}))
    ui.show_separator()

    ui.show_info("Resultados de Buscadores:")
    ui.engine_results_table(results.get("buscadores", {}))
    ui.show_separator()

    ui.show_info("Resultados de GitHub:")
    ui.github_table(results.get("github", {}))
    ui.show_separator()

    ui.show_info("Resultados de Reddit:")
    ui.reddit_table(results.get("reddit", {}))
    ui.show_separator()

    json_path = None
    pdf_path = None

    if not no_json:
        ui.show_info("Generando reporte JSON...")
        try:
            json_path = reporter.export_json(results, phone_input)
            ui.show_success("Reporte JSON generado.")
        except Exception as e:
            ui.show_error(f"Error al generar JSON: {e}")
            logger.error("Error al generar JSON: %s", e)

    if not no_pdf:
        ui.show_info("Generando reporte PDF...")
        try:
            pdf_path = reporter.export_pdf(results, phone_input)
            ui.show_success("Reporte PDF generado.")
        except Exception as e:
            ui.show_error(f"Error al generar PDF: {e}")
            logger.error("Error al generar PDF: %s", e)

    ui.show_report_paths(json_path, pdf_path)

    return results


def interactive_mode(no_json=False, no_pdf=False):
    while True:
        ui.show_banner()
        print()
        ui.show_info("Introduce el numero telefonico completo con codigo de pais.")
        ui.show_info("Ejemplos: [bold]+521234567890[/bold], [bold]+34600123456[/bold], [bold]+12345678901[/bold]")
        ui.show_info("Escribe [bold red]salir[/bold red] para terminar.")
        print()

        phone_input = input("  [SearchPhone] > ").strip()

        if phone_input.lower() in ("salir", "exit", "quit", "q"):
            ui.show_info("Saliendo de SearchPhone. ¡Hasta pronto!")
            break

        if not phone_input:
            ui.show_error("No ingresaste ningun numero.")
            continue

        print()
        run_phone_osint(phone_input, no_json=no_json, no_pdf=no_pdf)
        print()
        ui.show_info("Presiona Enter para continuar o escribe [bold red]salir[/bold red]...")
        cont = input("  [SearchPhone] > ").strip().lower()
        if cont in ("salir", "exit", "quit", "q"):
            ui.show_info("Saliendo de SearchPhone. ¡Hasta pronto!")
            break
        ui._safe_clear()


def main():
    args = parse_args()

    if args.version:
        print(f"SearchPhone_Kant v{__version__}")
        sys.exit(0)

    setup_logging(verbose=args.verbose)
    logger = get_logger()
    logger.info("=== SearchPhone_Kant v%s iniciado ===", __version__)

    load_config()

    if args.number:
        print()
        run_phone_osint(
            args.number,
            no_json=args.no_json,
            no_pdf=args.no_pdf,
        )
        print()
    else:
        interactive_mode(
            no_json=args.no_json,
            no_pdf=args.no_pdf,
        )


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print()
        ui.show_warning("Interrupcion del usuario. Saliendo...")
        sys.exit(0)
    except Exception as e:
        ui.show_error(f"Error fatal: {e}")
        get_logger().error("Error fatal: %s", e, exc_info=True)
        sys.exit(1)
