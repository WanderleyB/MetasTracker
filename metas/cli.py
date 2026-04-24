from datetime import date
from typing import Annotated, Optional

import typer
from rich.prompt import Confirm, IntPrompt, Prompt

from . import __version__
from . import database as db
from .display import (
    console,
    render_checkin_result,
    render_dashboard,
    render_goal_created,
    render_goals_table,
    render_header,
)
from .models import Frequency, Goal, Unit

app = typer.Typer(
    name="metas",
    help="Sistema de rastreamento de metas pessoais com check-in diario.",
    rich_markup_mode=None,
    no_args_is_help=False,
    add_completion=False,
    pretty_exceptions_enable=False,
)


def _ensure_db() -> None:
    db.init_db()


@app.callback(invoke_without_command=True)
def main(ctx: typer.Context) -> None:
    """Exibe o dashboard do mês atual quando chamado sem subcomandos."""
    _ensure_db()
    if ctx.invoked_subcommand is None:
        today = date.today()
        goals = db.list_goals(year=today.year, month=today.month)
        progresses = [db.get_goal_progress(g) for g in goals]
        render_dashboard(progresses, today.year, today.month)


# ── add ──────────────────────────────────────────────────────────────────────

@app.command()
def add(
    name: Annotated[Optional[str], typer.Argument(help="Nome da meta")] = None,
) -> None:
    """Adiciona uma nova meta ao sistema."""
    _ensure_db()
    render_header()
    console.print("\n[bold cyan]➕ Nova Meta[/bold cyan]\n")

    if name is None:
        name = Prompt.ask("[bold]Nome da meta[/bold]", console=console)

    description = Prompt.ask(
        "[bold]Descrição[/bold] [dim](opcional, Enter para pular)[/dim]",
        default="",
        console=console,
    )

    console.print("\n[bold]Unidade da meta:[/bold]")
    console.print("  [cyan]1[/cyan] — Horas (h)")
    console.print("  [cyan]2[/cyan] — Minutos (min)")
    console.print("  [cyan]3[/cyan] — Vezes (vez)")
    unit_choice = IntPrompt.ask("Escolha", choices=["1", "2", "3"], console=console)
    unit = {1: Unit.HOURS, 2: Unit.MINUTES, 3: Unit.TIMES}[unit_choice]

    target_value = float(
        Prompt.ask(
            f"[bold]Quantidade diária[/bold] [dim]({unit.value})[/dim]",
            console=console,
        )
    )

    today = date.today()
    year_input = IntPrompt.ask("[bold]Ano[/bold]", default=today.year, console=console)
    month_input = IntPrompt.ask(
        "[bold]Mês[/bold] [dim](1-12)[/dim]",
        default=today.month,
        console=console,
    )

    if not (1 <= month_input <= 12):
        console.print("[red]Mês inválido.[/red]")
        raise typer.Exit(1)

    goal = Goal(
        name=name,
        description=description,
        target_value=target_value,
        unit=unit,
        year=year_input,
        month=month_input,
    )
    created = db.create_goal(goal)
    console.print()
    render_goal_created(created)


# ── check ─────────────────────────────────────────────────────────────────────

@app.command()
def check(
    goal_id: Annotated[Optional[int], typer.Argument(help="ID da meta (omita para escolher interativamente)")] = None,
    day: Annotated[Optional[int], typer.Option("--day", "-d", help="Dia do check-in (padrão: hoje)")] = None,
    notes: Annotated[str, typer.Option("--notes", "-n", help="Observações")] = "",
) -> None:
    """Registra ou remove o check-in de uma meta para um dia."""
    _ensure_db()

    today = date.today()
    target_date = date(today.year, today.month, day) if day else today

    goals = db.list_goals(year=today.year, month=today.month)

    if not goals:
        console.print("[yellow]Nenhuma meta ativa este mês. Use [bold]metas add[/bold] para criar.[/yellow]")
        raise typer.Exit()

    if goal_id is None:
        render_header()
        console.print(f"\n[bold cyan]✓ Check-in — {target_date.strftime('%d/%m/%Y')}[/bold cyan]\n")
        for g in goals:
            checkin = db.get_checkin_for_date(g.id, target_date)  # type: ignore[arg-type]
            status = "[green]✓[/green]" if (checkin and checkin.done) else "[dim]○[/dim]"
            console.print(f"  [{g.id}] {status} [bold]{g.name}[/bold]  [dim]{g.target_label} {g.frequency.value}[/dim]")

        console.print()
        goal_id = IntPrompt.ask("[bold]ID da meta[/bold]", console=console)

    goal = db.get_goal(goal_id)
    if goal is None:
        console.print(f"[red]Meta #{goal_id} não encontrada.[/red]")
        raise typer.Exit(1)

    checkin, done = db.toggle_checkin(goal.id, target_date, notes)  # type: ignore[arg-type]
    render_checkin_result(goal, done, target_date)


# ── status ────────────────────────────────────────────────────────────────────

@app.command()
def status(
    month: Annotated[Optional[int], typer.Option("--month", "-m", help="Mês (1-12)")] = None,
    year: Annotated[Optional[int], typer.Option("--year", "-y", help="Ano")] = None,
) -> None:
    """Exibe o dashboard de progresso do mês."""
    _ensure_db()
    today = date.today()
    y = year or today.year
    m = month or today.month

    if not (1 <= m <= 12):
        console.print("[red]Mês inválido (1-12).[/red]")
        raise typer.Exit(1)

    goals = db.list_goals(year=y, month=m)
    progresses = [db.get_goal_progress(g) for g in goals]
    render_dashboard(progresses, y, m)


# ── goals ─────────────────────────────────────────────────────────────────────

@app.command()
def goals(
    all_goals: Annotated[bool, typer.Option("--all", "-a", help="Incluir metas inativas")] = False,
) -> None:
    """Lista todas as metas cadastradas."""
    _ensure_db()
    goal_list = db.list_goals(active_only=not all_goals)
    render_header()
    console.print()
    render_goals_table(goal_list)


# ── delete ────────────────────────────────────────────────────────────────────

@app.command()
def delete(
    goal_id: Annotated[int, typer.Argument(help="ID da meta a remover")],
    force: Annotated[bool, typer.Option("--force", "-f", help="Não pedir confirmação")] = False,
) -> None:
    """Remove permanentemente uma meta e todos os seus check-ins."""
    _ensure_db()
    goal = db.get_goal(goal_id)
    if goal is None:
        console.print(f"[red]Meta #{goal_id} não encontrada.[/red]")
        raise typer.Exit(1)

    console.print(f"Meta: [bold]{goal.name}[/bold] — {goal.period_label}")
    if not force:
        confirmed = Confirm.ask(
            "[bold red]Tem certeza? Esta ação removerá a meta e todos os check-ins.[/bold red]",
            default=False,
            console=console,
        )
        if not confirmed:
            console.print("[dim]Operação cancelada.[/dim]")
            raise typer.Exit()

    db.delete_goal(goal_id)
    console.print(f"[green]Meta [bold]{goal.name}[/bold] removida.[/green]")


# ── archive ───────────────────────────────────────────────────────────────────

@app.command()
def archive(
    goal_id: Annotated[int, typer.Argument(help="ID da meta a arquivar")],
) -> None:
    """Arquiva uma meta (desativa sem apagar os dados)."""
    _ensure_db()
    goal = db.get_goal(goal_id)
    if goal is None:
        console.print(f"[red]Meta #{goal_id} não encontrada.[/red]")
        raise typer.Exit(1)

    db.deactivate_goal(goal_id)
    console.print(f"[yellow]Meta [bold]{goal.name}[/bold] arquivada.[/yellow]")


# ── version ───────────────────────────────────────────────────────────────────

@app.command()
def version() -> None:
    """Exibe a versão do sistema."""
    console.print(f"[cyan]metas-tracker[/cyan] v[bold]{__version__}[/bold]")
