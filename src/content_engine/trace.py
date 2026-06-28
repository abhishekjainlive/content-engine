"""Observability — colored tracing + banners.

Convention (CLAUDE.md §5.3): trace everything. Each agent logs what it's doing through here,
so a pipeline run is legible at a glance. This is a thin, dependency-light layer over `rich`;
keep it free of business logic so every module can import it without cycles.
"""

from __future__ import annotations

from rich.console import Console
from rich.panel import Panel

_console = Console()


def banner(title: str, subtitle: str | None = None) -> None:
    """Print a stage banner — used to mark the start of a pipeline stage."""
    body = f"[bold]{title}[/bold]"
    if subtitle:
        body += f"\n[dim]{subtitle}[/dim]"
    _console.print(Panel(body, expand=False, border_style="cyan"))


def trace(stage: str, message: str) -> None:
    """Log a single step within a stage, e.g. trace("Research", "running 3 searches")."""
    _console.print(f"[cyan]\\[{stage}][/cyan] {message}")


def warn(stage: str, message: str) -> None:
    """Log a non-fatal warning (e.g. a loop hitting its iteration cap)."""
    _console.print(f"[yellow]\\[{stage}] ⚠ {message}[/yellow]")


def error(stage: str, message: str) -> None:
    """Log an error condition."""
    _console.print(f"[red]\\[{stage}] ✗ {message}[/red]")
