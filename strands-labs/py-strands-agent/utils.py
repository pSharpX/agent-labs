from rich.console import Console
from rich.live import Live
from rich.markdown import Markdown
from rich.panel import Panel
from rich.syntax import Syntax


console = Console()

def display_code(code: str) -> None:
    """Display Python code with syntax highlighting."""
    syntax = Syntax(
        code,
        lexer="python",
        theme="monokai",
        line_numbers=True,
        word_wrap=True,
    )

    console.print(
        Panel(
            syntax,
            title="[bold cyan]Generated Python Code[/bold cyan]",
            border_style="blue",
            padding=(1, 2),
        )
    )

def display_markdown(content: str) -> None:
    """Display Markdown code with syntax highlighting."""
    console.print(Markdown(content))

async def adisplay_markdown(chunks) -> None:
    """Display Python code with syntax highlighting."""

    with Live(console=console, auto_refresh=False) as live:
        response = ""

        async for chunk in chunks:
            response += chunk
            live.update(Markdown(response), refresh=True)


