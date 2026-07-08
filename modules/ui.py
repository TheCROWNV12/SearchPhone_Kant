import os
import sys
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
from rich.text import Text
from rich import box
from modules.logger import get_logger

logger = get_logger()
console = Console()


def _safe_clear():
    try:
        console.clear()
    except Exception:
        try:
            os.system("cls" if os.name == "nt" else "clear")
        except Exception:
            print("\n" * 3)


def show_banner():
    banner = r"""
 ╔══════════════════════════════════════════════════════╗
 ║                                                      ║
 ║     ███████╗███████╗ █████╗ ██████╗ ███████╗        ║
 ║     ██╔════╝██╔════╝██╔══██╗██╔══██╗██╔════╝        ║
 ║     ███████╗█████╗  ███████║██████╔╝█████╗          ║
 ║     ╚════██║██╔══╝  ██╔══██║██╔══██╗██╔══╝          ║
 ║     ███████║███████╗██║  ██║██║  ██║███████╗        ║
 ║     ╚══════╝╚══════╝╚═╝  ╚═╝╚═╝  ╚═╝╚══════╝        ║
 ║                                                      ║
 ║     ██████╗ ██╗  ██╗ ██████╗ ███╗   ██╗███████╗    ║
 ║     ██╔══██╗██║  ██║██╔═══██╗████╗  ██║██╔════╝    ║
 ║     ██████╔╝███████║██║   ██║██╔██╗ ██║█████╗      ║
 ║     ██╔═══╝ ██╔══██║██║   ██║██║╚██╗██║██╔══╝      ║
 ║     ██║     ██║  ██║╚██████╔╝██║ ╚████║███████╗    ║
 ║     ╚═╝     ╚═╝  ╚═╝ ╚═════╝ ╚═╝  ╚═══╝╚══════╝    ║
 ║                                                      ║
 ║            OSINT Telephone Search Tool               ║
 ║        Multi-source parallel information             ║
 ║                                                      ║
 ╚══════════════════════════════════════════════════════╝
    """
    styled = Text(banner, style="bold cyan")
    console.print(styled)


def show_info(message):
    console.print(f"[bold blue][i][/bold blue] {message}")


def show_success(message):
    console.print(f"[bold green][+][/bold green] {message}")


def show_error(message):
    console.print(f"[bold red][!][/bold red] {message}")


def show_warning(message):
    console.print(f"[bold yellow][*][/bold yellow] {message}")


def show_separator():
    console.print("[bold cyan]" + "=" * 60 + "[/bold cyan]")


def validation_table(data):
    if "error" in data:
        console.print(Panel(f"[red]{data['error']}[/red]", title="Validacion"))
        return

    table = Table(
        title="[bold cyan]Validacion y datos locales (phonenumbers)[/bold cyan]",
        box=box.ROUNDED,
        border_style="cyan",
        header_style="bold cyan",
    )
    table.add_column("Campo", style="bold white")
    table.add_column("Valor", style="white")

    fields = [
        ("E.164", data.get("e164", "-")),
        ("Nacional", data.get("nacional", "-")),
        ("Internacional", data.get("internacional", "-")),
        ("Codigo Pais", data.get("codigo_pais", "-")),
        ("Region (ISO)", data.get("region", "-")),
        ("Ubicacion (ES)", data.get("ubicacion_es", "-")),
        ("Ubicacion (EN)", data.get("ubicacion_en", "-")),
        ("Zonas Horarias", data.get("zonas_horarias", "-")),
        ("Carrier", data.get("carrier", "-")),
        ("Tipo Linea", data.get("tipo_linea", "-")),
    ]
    for field, value in fields:
        table.add_row(field, value)
    console.print(table)


def numverify_table(data):
    if "error" in data:
        console.print(Panel(f"[red]{data['error']}[/red]", title="Numverify"))
        return

    table = Table(
        title="[bold yellow]API Numverify[/bold yellow]",
        box=box.ROUNDED,
        border_style="yellow",
        header_style="bold yellow",
    )
    table.add_column("Campo", style="bold white")
    table.add_column("Valor", style="white")

    fields = [
        ("Valido", str(data.get("valido", "-"))),
        ("Local", str(data.get("numero_local", "-"))),
        ("Internacional", str(data.get("numero_internacional", "-"))),
        ("Pais", str(data.get("nombre_pais", "-"))),
        ("Localizacion", str(data.get("localizacion", "-"))),
        ("Carrier", str(data.get("carrier", "-"))),
        ("Tipo Linea", str(data.get("tipo_linea", "-"))),
    ]
    for field, value in fields:
        table.add_row(field, value)
    console.print(table)


def engine_results_table(engine_data):
    engine_names = {"google": "Google", "bing": "Bing", "duckduckgo": "DuckDuckGo"}

    for key, label in engine_names.items():
        data = engine_data.get(key, {})
        if "error" in data:
            console.print(Panel(f"[red]{data['error']}[/red]", title=label))
            continue

        resultados = data.get("resultados", [])
        if not resultados:
            console.print(Panel(f"[yellow]Sin resultados en {label}[/yellow]", title=label))
            continue

        table = Table(
            title=f"[bold green]{label}[/bold green] — {len(resultados)} resultados",
            box=box.SIMPLE,
            border_style="green",
            header_style="bold green",
        )
        table.add_column("#", style="dim", width=3)
        table.add_column("Titulo", style="white", no_wrap=False)
        table.add_column("URL", style="blue", no_wrap=False)
        table.add_column("Snippet", style="white", no_wrap=False)

        for i, r in enumerate(resultados[:7], 1):
            table.add_row(
                str(i),
                str(r.get("titulo", "-"))[:80],
                str(r.get("url", "-"))[:80],
                str(r.get("snippet", "-"))[:150],
            )
        console.print(table)


def github_table(data):
    if "error" in data and not data.get("resultados"):
        console.print(Panel(f"[red]{data['error']}[/red]", title="GitHub"))
        return

    resultados = data.get("resultados", [])
    if not resultados:
        console.print(Panel("[yellow]No se encontraron resultados en GitHub[/yellow]", title="GitHub"))
        return

    fuente = data.get("fuente", "")
    subtitle = f" — fuente: {fuente}" if fuente else ""
    table = Table(
        title=f"[bold magenta]GitHub{subtitle} — {data.get('total', len(resultados))} resultados[/bold magenta]",
        box=box.ROUNDED,
        border_style="magenta",
        header_style="bold magenta",
    )
    table.add_column("#", style="dim", width=3)
    table.add_column("Archivo", style="white")
    table.add_column("Repo", style="white")
    table.add_column("URL", style="blue", no_wrap=False)

    for i, r in enumerate(resultados[:8], 1):
        table.add_row(
            str(i),
            str(r.get("archivo", "-"))[:40],
            str(r.get("repo", "-"))[:40],
            str(r.get("url", "-"))[:80],
        )
    console.print(table)


def reddit_table(data):
    if "error" in data:
        console.print(Panel(f"[red]{data['error']}[/red]", title="Reddit"))
        return

    resultados = data.get("resultados", [])
    if not resultados:
        console.print(Panel("[yellow]No se encontraron menciones en Reddit[/yellow]", title="Reddit"))
        return

    table = Table(
        title=f"[bold orange1]Reddit — {data.get('total', len(resultados))} resultados[/bold orange1]",
        box=box.ROUNDED,
        border_style="orange1",
        header_style="bold orange1",
    )
    table.add_column("#", style="dim", width=3)
    table.add_column("Titulo", style="white", no_wrap=False)
    table.add_column("Subreddit", style="yellow")
    table.add_column("URL", style="blue", no_wrap=False)

    for i, r in enumerate(resultados[:8], 1):
        table.add_row(
            str(i),
            str(r.get("titulo", "-"))[:80],
            str(r.get("subreddit", "-")),
            str(r.get("url", "-"))[:80],
        )
    console.print(table)


def show_report_paths(json_path, pdf_path):
    show_success("Reportes generados automaticamente:")
    if json_path:
        console.print(f"  [green]JSON:[/green] {json_path}")
    if pdf_path:
        console.print(f"  [green]PDF:[/green] {pdf_path}")
    show_separator()


def get_progress():
    return Progress(
        SpinnerColumn(spinner_name="dots"),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(bar_width=None),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        console=console,
    )
