from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax
from rich.live import Live
from rich.markdown import Markdown
from strands import Agent
from textual import work, on
from textual.app import App, ComposeResult
from textual.containers import VerticalScroll, Horizontal, Vertical
from textual.widgets import Footer, Header, Input, Static, DirectoryTree, Button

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


IMAGE_FORMATS = {
    ".png": "png",
    ".jpg": "jpeg",
    ".jpeg": "jpeg",
    ".gif": "gif",
    ".webp": "webp",
}

TEXT_EXTENSIONS = {
    ".txt",
    ".md",
    ".py",
    ".js",
    ".ts",
    ".json",
    ".yaml",
    ".yml",
    ".toml",
    ".csv",
    ".log",
    ".html",
    ".css",
    ".sh",
}

MAX_TEXT_BYTES = 200_000

class ChatMessage(Static):
    """A single message bubble in the conversation history."""

    def __init__(self, role: str, content: str) -> None:
        super().__init__(f"[b]{role}:[/b] {content}")
        self.add_class(f"msg-{role.lower()}")

class ChatApp(App):
    """Dialog-based terminal chat app with DirectoryTree file upload & multimodal Strands Agent."""

    CSS = """
    Screen {
        layout: vertical;
    }

    #main-body {
        height: 1fr;
        margin: 1 2 0 2;
    }

    #sidebar {
        width: 34;
        border: round $secondary;
        padding: 0 1;
        margin-right: 1;
    }

    #sidebar-title {
        text-style: bold;
        padding: 1 0;
    }

    #file-tree {
        height: 1fr;
    }

    #chat-pane {
        width: 1fr;
        layout: vertical;
    }

    #chat-history {
        height: 1fr;
        padding: 1 2;
        border: round $accent;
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

    #attachment-bar {
        height: auto;
        padding: 0 1;
        margin-top: 1;
        layout: horizontal;
        align-vertical: middle;
    }

    #attachment-label {
        width: 1fr;
        color: $warning;
    }

    #input-row {
        height: auto;
        margin: 1 2;
        layout: horizontal;
    }

    #prompt-input {
        width: 1fr;
    }
    """

    BINDINGS = [
        ("ctrl+c", "quit", "Quit"),
        ("ctrl+l", "clear_chat", "Clear History"),
        ("ctrl+x", "clear_attachment", "Detach File"),
    ]

    def __init__(self, agent: Agent, root_dir: str = ".") -> None:
        super().__init__()
        self.root_dir = Path(root_dir).resolve()
        self.attached_file: Path | None = None
        # Strands Agent maintains conversation history automatically across calls.
        self.agent = agent

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Horizontal(id="main-body"):
            with Vertical(id="sidebar"):
                yield Static("Files (click to attach)", id="sidebar-title")
                yield DirectoryTree(self.root_dir, id="file-tree")
            with Vertical(id="chat-pane"):
                yield VerticalScroll(id="chat-history")
                with Horizontal(id="attachment-bar"):
                    yield Static("Attached: none", id="attachment-label")
                    yield Button("Detach", id="detach-btn", variant="warning")
        with Horizontal(id="input-row"):
            yield Input(
                placeholder="Type a message (optional if image attached) and press Enter...",
                id="prompt-input",
            )
        yield Footer()

    def on_mount(self) -> None:
        self.add_message("System", "Strands Agent ready. Type a message to start.")
        self.query_one("#prompt-input", Input).focus()

    @on(DirectoryTree.FileSelected)
    def on_file_selected(self, event: DirectoryTree.FileSelected) -> None:
        path = event.path.resolve()
        if not path.is_file():
            return
        self.attached_file = path
        self.query_one("#attachment-label", Static).update(f"Attached: {path.name}")
        self.add_message("System", f"Attached file: [cyan]{path}[/cyan]")

    @on(Button.Pressed, "#detach-btn")
    def on_detach_pressed(self) -> None:
        self.action_clear_attachment()

    def action_clear_attachment(self) -> None:
        if self.attached_file is not None:
            name = self.attached_file.name
            self.attached_file = None
            self.query_one("#attachment-label", Static).update("Attached: none")
            self.add_message("System", f"Detached {name}.")

    def add_message(self, role: str, content: str) -> ChatMessage:
        history = self.query_one("#chat-history", VerticalScroll)
        msg = ChatMessage(role, content)
        history.mount(msg)
        msg.scroll_visible()
        return msg

    def _build_content_blocks(self, user_text: str, file_path: Path | None) -> list[dict]:
        blocks: list[dict] = []
        prompt_text = user_text or "Describe the attached file."

        if file_path is not None:
            ext = file_path.suffix.lower()
            if ext in IMAGE_FORMATS:
                image_bytes = file_path.read_bytes()
                blocks.append({"text": prompt_text})
                blocks.append(
                    {
                        "image": {
                            "format": IMAGE_FORMATS[ext],
                            "source": {"bytes": image_bytes},
                        }
                    }
                )
                return blocks

            if ext in TEXT_EXTENSIONS:
                raw = file_path.read_bytes()
                if len(raw) > MAX_TEXT_BYTES:
                    raise ValueError(
                        f"{file_path.name} exceeds {MAX_TEXT_BYTES} bytes."
                    )
                text_content = raw.decode("utf-8", errors="replace")
                combined = (
                    f"{prompt_text}\n\n"
                    f"--- Attached file: {file_path.name} ---\n{text_content}"
                )
                blocks.append({"text": combined})
                return blocks

            raise ValueError(
                f"Unsupported file type '{ext}'. Use an image "
                f"({', '.join(IMAGE_FORMATS)}) or text/code file."
            )

        blocks.append({"text": prompt_text})
        return blocks

    async def on_input_submitted(self, event: Input.Submitted) -> None:
        user_text = event.value.strip()
        file_path = self.attached_file
        if not user_text and file_path is None:
            return

        input_widget = self.query_one("#prompt-input", Input)
        input_widget.value = ""
        input_widget.disabled = True

        display_text = user_text or "(image/file prompt)"
        if file_path is not None:
            display_text = f"{display_text} [dim]\\[{file_path.name}][/dim]"
        self.add_message("User", display_text)

        # Clear attachment after queuing the turn so subsequent turns stay clean.
        self.attached_file = None
        self.query_one("#attachment-label", Static).update("Attached: none")

        pending = self.add_message("Assistant", "Thinking...")
        self.run_agent(user_text, file_path, pending)

    @work(thread=True)
    def run_agent(self, user_text: str, file_path: Path | None, pending_widget: ChatMessage) -> None:
        try:
            content_blocks = self._build_content_blocks(user_text, file_path)
            result = self.agent(content_blocks)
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
        self.attached_file = None
        self.query_one("#attachment-label", Static).update("Attached: none")
        self.add_message("System", "Conversation history cleared.")

