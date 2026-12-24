from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax
from rich.live import Live
from rich.markdown import Markdown
from strands import Agent
from textual import work
from textual.app import App, ComposeResult
from textual.containers import VerticalScroll
from textual.widgets import Footer, Header, Input, Static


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

async def adisplay_markdown(chunks) -> None:
    """Display Python code with syntax highlighting."""

    with Live(console=console, auto_refresh=False) as live:
        response = ""

        async for chunk in chunks:
            response += chunk
            live.update(Markdown(response), refresh=True)


class ChatMessage(Static):
    """A single message bubble in the conversation history."""

    def __init__(self, role: str, content: str) -> None:
        super().__init__(f"[b]{role}:[/b] {content}")
        self.add_class(f"msg-{role.lower()}")

class ChatApp(App):
    """A dialog-based terminal chat app powered by an Agent."""

    CSS = """
    Screen {
        layout: vertical;
    }

    #chat-history {
        height: 1fr;
        padding: 1 2;
        border: round $accent;
        margin: 1 2 0 2;
    }

    ChatMessage {
        margin: 0 0 1 0;
        padding: 0 1;
        width: 100%;
    }

    .msg-user {
        color: $text;
        background: $boost;
        border-left: thick $primary;
    }

    .msg-assistant {
        color: $text;
        background: $panel;
        border-left: thick $success;
    }

    .msg-system {
        color: $text-muted;
        text-style: italic;
    }

    #prompt-input {
        dock: bottom;
        margin: 1 2;
    }
    """

    BINDINGS = [
        ("ctrl+c", "quit", "Quit"),
        ("ctrl+l", "clear_chat", "Clear History"),
    ]

    def __init__(self, agent: Agent) -> None:
        super().__init__()
        # Strands Agent maintains conversation history automatically across calls.
        self.agent = agent

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        yield VerticalScroll(id="chat-history")
        yield Input(placeholder="Type a message and press Enter...", id="prompt-input")
        yield Footer()

    def on_mount(self) -> None:
        self.add_message("System", "Strands Agent ready. Type a message to start.")
        self.query_one("#prompt-input", Input).focus()

    def add_message(self, role: str, content: str) -> ChatMessage:
        history = self.query_one("#chat-history", VerticalScroll)
        msg = ChatMessage(role, content)
        history.mount(msg)
        msg.scroll_visible()
        return msg

    async def on_input_submitted(self, event: Input.Submitted) -> None:
        user_text = event.value.strip()
        if not user_text:
            return

        input_widget = self.query_one("#prompt-input", Input)
        input_widget.value = ""
        input_widget.disabled = True

        self.add_message("User", user_text)
        pending = self.add_message("Assistant", "Thinking...")

        self.run_agent(user_text, pending)

    @work(thread=True)
    def run_agent(self, user_text: str, pending_widget: ChatMessage) -> None:
        try:
            # Calling self.agent(user_text) appends both the user turn and
            # assistant reply to self.agent.messages automatically.
            result = self.agent(user_text)
            reply = str(result)
        except Exception as exc:
            reply = f"[red]Error: {exc}[/red]"

        self.call_from_thread(self._finish_reply, pending_widget, reply)

    def _finish_reply(self, pending_widget: ChatMessage, reply: str) -> None:
        pending_widget.update(f"[b]Assistant:[/b] {reply}")
        pending_widget.scroll_visible()

        input_widget = self.query_one("#prompt-input", Input)
        input_widget.disabled = False
        input_widget.focus()

    def action_clear_chat(self) -> None:
        """Reset both the UI history and the agent's internal conversation state."""
        history = self.query_one("#chat-history", VerticalScroll)
        history.remove_children()
        self.agent.messages.clear()
        self.add_message("System", "Conversation history cleared.")

