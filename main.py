#!/usr/bin/env python3
"""
autocommit — fake GitHub activity generator
"""

from datetime import date, timedelta

import click
from rich.console import Console
from rich.panel import Panel
from rich.progress import BarColumn, Progress, SpinnerColumn, TaskProgressColumn, TextColumn
from rich.table import Table
from rich import print as rprint

from engine import CommitEngine
import pixel_font

console = Console()


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

@click.group()
def cli():
    """Automatically generate backdated commits to keep your GitHub graph green."""


@cli.command()
@click.option(
    "--repo",
    default=".",
    show_default=True,
    help="Path to the target git repository (will be created if missing).",
)
@click.option(
    "--remote",
    default=None,
    help="GitHub remote URL (e.g. https://github.com/you/repo.git). Optional — set once.",
)
@click.option(
    "--start",
    default=None,
    help="Start date  YYYY-MM-DD  (default: 365 days ago).",
)
@click.option(
    "--end",
    default=None,
    help="End date  YYYY-MM-DD  (default: today).",
)
@click.option("--min", "min_per_day", default=1, show_default=True, help="Minimum commits per day.")
@click.option("--max", "max_per_day", default=5, show_default=True, help="Maximum commits per day.")
@click.option(
    "--skip-weekends",
    is_flag=True,
    default=False,
    help="Skip Saturdays and Sundays.",
)
@click.option(
    "--push",
    is_flag=True,
    default=False,
    help="Push to remote after generating commits.",
)
@click.option(
    "--force-push",
    is_flag=True,
    default=False,
    help="Force-push (useful when rewriting history).",
)
def run(repo, remote, start, end, min_per_day, max_per_day, skip_weekends, push, force_push):
    """Generate backdated commits and optionally push to GitHub."""

    console.print(
        Panel.fit(
            "[bold green]autocommit[/bold green] — GitHub activity generator",
            border_style="green",
        )
    )

    # --- Validate dates ---
    today = date.today()
    start_date = date.fromisoformat(start) if start else today - timedelta(days=365)
    end_date = date.fromisoformat(end) if end else today

    if start_date > end_date:
        console.print("[red]Error:[/red] --start must be before --end.")
        raise SystemExit(1)

    if min_per_day > max_per_day:
        console.print("[red]Error:[/red] --min must be ≤ --max.")
        raise SystemExit(1)

    # --- Summary table ---
    table = Table(show_header=False, box=None, padding=(0, 1))
    table.add_row("[dim]Repo[/dim]", f"[cyan]{repo}[/cyan]")
    if remote:
        table.add_row("[dim]Remote[/dim]", f"[cyan]{remote}[/cyan]")
    table.add_row("[dim]Date range[/dim]", f"[cyan]{start_date}[/cyan] → [cyan]{end_date}[/cyan]")
    table.add_row("[dim]Commits/day[/dim]", f"[cyan]{min_per_day}[/cyan] – [cyan]{max_per_day}[/cyan]")
    table.add_row("[dim]Skip weekends[/dim]", "[cyan]yes[/cyan]" if skip_weekends else "[cyan]no[/cyan]")
    table.add_row("[dim]Push[/dim]", "[cyan]yes[/cyan]" if push else "[cyan]no[/cyan]")
    console.print(table)
    console.print()

    # --- Confirm ---
    days = (end_date - start_date).days + 1
    approx = int(days * (min_per_day + max_per_day) / 2 * (5 / 7 if skip_weekends else 1))
    console.print(f"Estimated ~[bold]{approx}[/bold] commits across [bold]{days}[/bold] days.")

    if not click.confirm("\nProceed?", default=True):
        console.print("[yellow]Aborted.[/yellow]")
        return

    # --- Engine ---
    engine = CommitEngine(repo)

    with console.status("[bold green]Initializing repository…[/bold green]"):
        engine.ensure_repo(remote_url=remote)

    # Progress tracking
    days_processed = [0]
    commits_made = [0]

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console,
        transient=False,
    ) as progress:
        qualifying_days = sum(
            1 for i in range(days)
            if not (skip_weekends and (start_date + timedelta(days=i)).weekday() >= 5)
        )
        task = progress.add_task("Generating commits…", total=qualifying_days)

        def on_day(d, count):
            days_processed[0] += 1
            commits_made[0] += count
            progress.advance(task)
            progress.update(
                task,
                description=f"[green]{d}[/green]  +{count} commit{'s' if count != 1 else ''}",
            )

        total = engine.generate(
            start=start_date,
            end=end_date,
            min_per_day=min_per_day,
            max_per_day=max_per_day,
            skip_weekends=skip_weekends,
            progress_cb=on_day,
        )

    console.print(f"\n[bold green]✓[/bold green] Created [bold]{total}[/bold] commits across [bold]{days_processed[0]}[/bold] days.\n")

    # --- Push ---
    if push or force_push:
        with console.status("[bold blue]Pushing to remote…[/bold blue]"):
            try:
                engine.push(force=force_push)
                console.print("[bold green]✓[/bold green] Pushed successfully.\n")
            except Exception as exc:
                console.print(f"[red]Push failed:[/red] {exc}\n")
                console.print(
                    "[yellow]Tip:[/yellow] Make sure the remote URL is set and you're authenticated "
                    "(e.g. via [cyan]gh auth login[/cyan] or SSH keys)."
                )
    else:
        console.print(
            "[dim]Tip: run with [/dim][cyan]--push[/cyan][dim] to push to GitHub, "
            "or [/dim][cyan]--force-push[/cyan][dim] to overwrite remote history.[/dim]"
        )


@cli.command()
@click.option("--repo", default=".", show_default=True, help="Path to the repository.")
@click.option("--remote", required=True, help="GitHub remote URL to set.")
def set_remote(repo, remote):
    """Set or update the GitHub remote URL for a repo."""
    engine = CommitEngine(repo)
    engine.ensure_repo(remote_url=remote)
    console.print(f"[bold green]✓[/bold green] Remote set to [cyan]{remote}[/cyan]")


# ---------------------------------------------------------------------------
# Pattern helpers
# ---------------------------------------------------------------------------

def _find_start_sunday(year: int | None) -> date:
    """Return the Sunday that anchors column 0 of the contribution graph."""
    if year:
        d = date(year, 1, 1)
    else:
        # 52 weeks back from today so the pattern fills the "last year" view
        d = date.today() - timedelta(weeks=52)
    # Python weekday: Mon=0 … Sun=6  →  days since last Sunday = (weekday+1) % 7
    days_back = (d.weekday() + 1) % 7
    return d - timedelta(days=days_back)


@cli.command()
@click.option(
    "--repo",
    default="~/github-pattern",
    show_default=True,
    help="Local path for the repo (created fresh if --fresh is used).",
)
@click.option("--remote", default=None, help="GitHub remote URL.")
@click.option(
    "--text",
    default="NIKO\u2764\ufe0f",
    show_default=True,
    help="Text to draw. Supports: N I K O S H E R (and ❤). "
         "Shorter text is auto-centered in the 52-week graph.",
)
@click.option(
    "--year",
    default=None,
    type=int,
    help="Target calendar year (default: last 52 weeks from today).",
)
@click.option(
    "--intensity",
    default=200,
    show_default=True,
    help="Commits per active pixel. Set well above your busiest day on other repos to guarantee darkest green.",
)
@click.option(
    "--bg-intensity",
    default=1,
    show_default=True,
    help="Commits per background day (creates a uniform light-green canvas so "
         "the pattern stands out). Set to 0 to leave background empty.",
)
@click.option(
    "--fresh",
    is_flag=True,
    default=False,
    help="Wipe existing git history before generating (required when re-drawing).",
)
@click.option("--push", is_flag=True, default=False, help="Push to remote when done.")
@click.option("--force-push", is_flag=True, default=False, help="Force-push to remote.")
def pattern(repo, remote, text, year, intensity, bg_intensity, fresh, push, force_push):
    """Draw text as pixel art on your GitHub contribution graph."""

    console.print(
        Panel.fit(
            "[bold green]autocommit[/bold green] — contribution graph art",
            border_style="green",
        )
    )

    # --- Validate text ---
    width = pixel_font.grid_width(text)
    if width == 0:
        console.print("[red]Error:[/red] Could not render any characters from the given text.")
        raise SystemExit(1)
    if width > 52:
        console.print(
            f"[red]Error:[/red] Text renders to [bold]{width}[/bold] columns "
            f"but the graph is only [bold]52[/bold] wide. "
            "Try shorter text or remove spaces."
        )
        raise SystemExit(1)

    start_sunday = _find_start_sunday(year)

    # --- Preview ---
    console.print("\n[bold]Preview:[/bold]")
    console.print(Panel(
        f"[green]{pixel_font.preview(text)}[/green]",
        border_style="dim",
        padding=(0, 1),
    ))

    table = Table(show_header=False, box=None, padding=(0, 1))
    table.add_row("[dim]Repo[/dim]", f"[cyan]{repo}[/cyan]")
    if remote:
        table.add_row("[dim]Remote[/dim]", f"[cyan]{remote}[/cyan]")
    table.add_row("[dim]Start Sunday[/dim]", f"[cyan]{start_sunday}[/cyan]")
    table.add_row("[dim]Grid width[/dim]", f"[cyan]{width}[/cyan] / 52 columns")
    table.add_row("[dim]Pattern intensity[/dim]", f"[cyan]{intensity}[/cyan] commits per pixel")
    table.add_row("[dim]Background intensity[/dim]", f"[cyan]{bg_intensity}[/cyan] commit(s) per day")
    table.add_row("[dim]Fresh repo[/dim]", "[cyan]yes[/cyan]" if fresh else "[cyan]no[/cyan]")
    console.print(table)

    active = pixel_font.active_cells(text)
    total_days = 52 * 7
    bg_days = total_days - len(active)
    est_commits = len(active) * intensity + bg_days * bg_intensity
    console.print(
        f"\nEstimated [bold]{est_commits:,}[/bold] commits "
        f"([bold]{len(active)}[/bold] pattern days × {intensity} + "
        f"[bold]{bg_days}[/bold] background days × {bg_intensity}).\n"
    )

    if not click.confirm("Proceed?", default=True):
        console.print("[yellow]Aborted.[/yellow]")
        return

    engine = CommitEngine(repo)

    if fresh:
        with console.status("[bold yellow]Wiping existing history…[/bold yellow]"):
            engine.reset(remote_url=remote)
    else:
        with console.status("[bold green]Initializing repository…[/bold green]"):
            engine.ensure_repo(remote_url=remote)

    days_done = [0]
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console,
        transient=False,
    ) as progress:
        task = progress.add_task("Drawing pattern…", total=total_days)

        def on_day(d, count):
            days_done[0] += 1
            progress.advance(task)
            progress.update(task, description=f"[green]{d}[/green]  +{count} commits")

        total = engine.generate_pattern(
            text=text,
            start_sunday=start_sunday,
            commits_per_pixel=intensity,
            bg_commits=bg_intensity,
            progress_cb=on_day,
        )

    console.print(f"\n[bold green]✓[/bold green] Created [bold]{total}[/bold] commits.\n")

    if push or force_push:
        with console.status("[bold blue]Pushing to remote…[/bold blue]"):
            try:
                engine.push(force=force_push)
                console.print("[bold green]✓[/bold green] Pushed successfully.\n")
            except Exception as exc:
                console.print(f"[red]Push failed:[/red] {exc}")
                console.print(
                    "[yellow]Tip:[/yellow] run [cyan]gh auth login[/cyan] first, "
                    "then re-run with [cyan]--push --force-push[/cyan]."
                )
    else:
        console.print(
            "[dim]Run with [/dim][cyan]--push[/cyan][dim] or "
            "[/dim][cyan]--force-push[/cyan][dim] to send to GitHub.[/dim]"
        )


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    cli()
