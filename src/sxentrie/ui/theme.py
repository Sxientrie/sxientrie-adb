from rich.console import Console
from rich.theme import Theme
from rich.panel import Panel
from rich.text import Text
from rich.table import Table
SXENTRIE_THEME = Theme({'dim': '#6b665e', 'base': '#948f85', 'accent': '#b5764d', 'ok': '#6b8e6d', 'fail': '#a65b4a', 'bright': '#d1cdc2', 'border': '#4a4744'})
console = Console(theme=SXENTRIE_THEME, highlight=False)

def _print_with_prefix(prefix: str, msg: str, style: str):
    grid = Table.grid(padding=(0, 1))
    grid.add_column(width=4, justify='right')
    grid.add_column(style=style)
    grid.add_row(prefix, msg)
    console.print(grid)

def display_welcome_message():
    console.print()
    banner = Text('sxentrie', style='accent')
    banner.append('  wireless adb', style='dim')
    console.print(Text.assemble('  ', banner))
    console.print('  ' + '─' * 38, style='border')

def display_process_step(msg: str):
    _print_with_prefix('[accent]▸[/accent]', msg, 'bright')

def print_status(msg: str):
    _print_with_prefix('[dim]│[/dim]', msg, 'base')

def print_detail(msg: str):
    _print_with_prefix('[dim]│[/dim]', msg, 'dim')

def print_instruction(msg: str):
    console.print('  ', end='')
    console.print(Panel(Text(msg, style='bright', justify='center'), border_style='border', padding=(1, 4), expand=False))

def print_success(msg: str):
    _print_with_prefix('[ok]✓[/ok]', msg, 'ok')
    console.print()

def print_error(msg: str):
    _print_with_prefix('[fail]✗[/fail]', msg, 'fail')
    console.print()