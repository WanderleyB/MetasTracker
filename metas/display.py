import calendar
import io
import sys
from datetime import date

from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from .models import Goal, GoalProgress

# Force UTF-8 on Windows to support Unicode characters
if sys.platform == "win32" and hasattr(sys.stdout, "buffer"):
    _stdout_utf8 = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    console = Console(file=_stdout_utf8, force_terminal=True)
else:
    console = Console()

MONTHS_PT = {
    1: "Janeiro", 2: "Fevereiro", 3: "Março", 4: "Abril",
    5: "Maio", 6: "Junho", 7: "Julho", 8: "Agosto",
    9: "Setembro", 10: "Outubro", 11: "Novembro", 12: "Dezembro",
}

WEEKDAYS_PT = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]


def _rate_color(rate: float) -> str:
    if rate >= 80:
        return "green"
    if rate >= 50:
        return "yellow"
    return "red"


def render_header() -> None:
    console.print(
        Panel(
            "[bold cyan]🎯 Metas Tracker[/bold cyan]\n"
            "[dim]Rastreamento de metas pessoais com check-in diário[/dim]",
            box=box.DOUBLE_EDGE,
            style="cyan",
        )
    )


def render_calendar(progress: GoalProgress) -> Panel:
    goal = progress.goal
    done_dates = {c.date for c in progress.check_ins if c.done}
    today = date.today()

    cal = calendar.monthcalendar(goal.year, goal.month)

    table = Table(box=None, show_header=True, padding=(0, 1))
    for wd in WEEKDAYS_PT:
        table.add_column(wd, justify="center", width=4)

    for week in cal:
        cells = []
        for day in week:
            if day == 0:
                cells.append("")
                continue
            d = date(goal.year, goal.month, day)
            is_today = d == today
            is_done = d in done_dates
            is_future = d > today

            if is_future:
                text = Text(f" {day:2d}", style="dim")
            elif is_done:
                text = Text(f"✓{day:2d}", style="bold green")
            elif is_today:
                text = Text(f" {day:2d}", style="bold yellow underline")
            else:
                text = Text(f"✗{day:2d}", style="red")
            cells.append(text)
        table.add_row(*cells)

    rate = progress.completion_rate
    color = _rate_color(rate)
    title = (
        f"[bold]{goal.name}[/bold]  "
        f"[dim]({goal.target_label} {goal.frequency.value})[/dim]  "
        f"[{color}]{progress.completed_days}/{progress.total_days} dias  {rate:.0f}%[/{color}]"
    )
    if progress.streak > 1:
        title += f"  [yellow]🔥 {progress.streak} dias seguidos[/yellow]"

    return Panel(table, title=title, title_align="left", border_style=color)


def render_dashboard(progresses: list[GoalProgress], year: int, month: int) -> None:
    render_header()
    console.print(
        f"\n[bold]📅 {MONTHS_PT[month]} {year}[/bold]  "
        f"[dim]Hoje: {date.today().strftime('%d/%m/%Y')}[/dim]\n"
    )

    if not progresses:
        console.print("[yellow]Nenhuma meta cadastrada para este período.[/yellow]")
        console.print("[dim]Use [bold]metas add[/bold] para adicionar uma meta.[/dim]\n")
        return

    for prog in progresses:
        console.print(render_calendar(prog))
        console.print()

    _render_summary_table(progresses)


def _render_summary_table(progresses: list[GoalProgress]) -> None:
    table = Table(
        title="Resumo do Mês",
        box=box.ROUNDED,
        show_lines=True,
        title_style="bold cyan",
    )
    table.add_column("#", style="dim", width=3, justify="right")
    table.add_column("Meta", style="bold", min_width=20)
    table.add_column("Objetivo", justify="center")
    table.add_column("Progresso", justify="center", min_width=20)
    table.add_column("Taxa", justify="right")
    table.add_column("Sequência", justify="center")

    for i, prog in enumerate(progresses, 1):
        rate = prog.completion_rate
        color = _rate_color(rate)
        bar_filled = int(rate / 5)
        bar = f"[{color}]{'█' * bar_filled}[/{color}][dim]{'░' * (20 - bar_filled)}[/dim]"
        streak = f"🔥 {prog.streak}" if prog.streak > 1 else f"{prog.streak}"
        table.add_row(
            str(i),
            prog.goal.name,
            prog.goal.target_label,
            bar,
            f"[{color}]{rate:.0f}%[/{color}]",
            streak,
        )

    console.print(table)
    console.print()


def render_goals_table(goals: list[Goal]) -> None:
    if not goals:
        console.print("[yellow]Nenhuma meta encontrada.[/yellow]")
        return

    table = Table(
        title="Todas as Metas",
        box=box.ROUNDED,
        show_lines=True,
        title_style="bold cyan",
    )
    table.add_column("ID", style="dim", width=4, justify="right")
    table.add_column("Meta", style="bold", min_width=20)
    table.add_column("Descrição", min_width=25)
    table.add_column("Objetivo", justify="center")
    table.add_column("Período", justify="center")
    table.add_column("Status", justify="center")

    for goal in goals:
        status = "[green]Ativa[/green]" if goal.active else "[dim]Inativa[/dim]"
        table.add_row(
            str(goal.id),
            goal.name,
            goal.description or "[dim]—[/dim]",
            goal.target_label,
            goal.period_label,
            status,
        )

    console.print(table)


def render_checkin_result(goal: Goal, done: bool, target_date: date) -> None:
    date_str = target_date.strftime("%d/%m/%Y")
    if done:
        console.print(
            Panel(
                f"[bold green]✓ Check-in registrado![/bold green]\n\n"
                f"Meta: [bold]{goal.name}[/bold]\n"
                f"Data: {date_str}",
                border_style="green",
            )
        )
    else:
        console.print(
            Panel(
                f"[bold yellow]✗ Check-in removido[/bold yellow]\n\n"
                f"Meta: [bold]{goal.name}[/bold]\n"
                f"Data: {date_str}",
                border_style="yellow",
            )
        )


def render_goal_created(goal: Goal) -> None:
    console.print(
        Panel(
            f"[bold green]✓ Meta criada com sucesso![/bold green]\n\n"
            f"[bold]{goal.name}[/bold]\n"
            f"Objetivo: [cyan]{goal.target_label} {goal.frequency.value}[/cyan]\n"
            f"Período: {goal.period_label}",
            border_style="green",
        )
    )
