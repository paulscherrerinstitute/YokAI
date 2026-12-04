import html
import re
from contextlib import contextmanager
from uuid import uuid4

from IPython import display

from .contextusage import CRITICAL, HIGH, NORMAL


MIN_FENCE_LENGTH = 3

SPINNER_STYLE = """<style>
@keyframes yokai-spin { to { transform: rotate(360deg); } }
.yokai-spinner {
    display: inline-block;
    box-sizing: border-box;
    width: 0.9em;
    height: 0.9em;
    vertical-align: -0.1em;
    border: 2px solid currentColor;
    border-right-color: transparent;
    border-radius: 50%;
    animation: yokai-spin 0.8s linear infinite;
}
</style>"""

SPINNER = '<span class="yokai-spinner"></span>'

CONTEXT_USAGE_COLORS = {
    NORMAL:   None,
    HIGH:     "var(--jp-warn-color0, #bf8803)",
    CRITICAL: "var(--jp-error-color0, #e51400)"
}


class NotebookFrontend:
    """
    Shows YokAI's output in a notebook cell's output with IPython.display:
    No threads, as the kernel sends each update itself.
    The browser turns the spinner beside the status, so the kernel sends no updates for it.
    """

    def __init__(self):
        self.progress_area = None

    @contextmanager
    def progress(self, status):
        self.progress_area = ProgressArea(status)
        try:
            yield
        finally:
            self.progress_area.end()
            self.progress_area = None

    def show_tool_call(self, text):
        # called only inside progress(), so progress_area is set
        self.progress_area.add_tool_call(text)

    def show_context_usage(self, text, level):
        color = CONTEXT_USAGE_COLORS[level]
        display.display(ContextUsage(text, color))

    def show_answer(self, text):
        display.display(display.Markdown(text))

    def show_error(self, text):
        text_block = make_text_block(text)
        display.display(display.Markdown(text_block))



class ProgressArea:
    """
    One output area, updated in place through its display ID:
    The status line, with a spinner, above the tool-call lines while the question runs,
    only the tool-call lines once it ends.
    """

    def __init__(self, status):
        self.display_id = uuid4().hex
        self.status = status
        self.tool_call_lines = []
        running = RunningProgress(self.status, self.tool_call_lines)
        display.display(running, display_id=self.display_id)

    def add_tool_call(self, text):
        self.tool_call_lines.append(text)
        running = RunningProgress(self.status, self.tool_call_lines)
        self.show(running)

    def end(self):
        text = as_plain_text(self.tool_call_lines)
        self.show(text)

    def show(self, obj):
        display.update_display(obj, display_id=self.display_id)



class RunningProgress:
    """
    The status above the tool-call lines,
    as HTML with a spinner before the status and as plain text for front ends that show no HTML
    """

    def __init__(self, status, tool_call_lines):
        self.lines = [status, *tool_call_lines]

    def __repr__(self):
        return "\n".join(self.lines)

    def _repr_html_(self):
        text = html.escape(repr(self))
        return f"{SPINNER_STYLE}<pre>{SPINNER} {text}</pre>"



class ContextUsage:
    """
    The context usage line, at every level as HTML and as plain text,
    so that it always looks the same way:
    - as HTML, monospace like the tool-call lines, in its color if it has one.
    - as plain text, for front ends that show no HTML, the bare line.
    """

    def __init__(self, text, color):
        self.text = text
        self.color = color

    def __repr__(self):
        return self.text

    def _repr_html_(self):
        text = html.escape(self.text)
        if self.color is None:
            return f"<pre>{text}</pre>"
        return f'<pre style="color: {self.color}">{text}</pre>'



def as_plain_text(lines):
    text = "\n".join(lines)
    return display.Pretty(text)


def make_text_block(text):
    """
    Markdown showing text exactly as the terminal does.
    As Markdown, it would lose line breaks and anything taken for HTML (<question>).
    The fence is longer than any run of backticks in text, so none of them closes it.
    """
    backtick_runs = re.findall("`+", text)
    lengths = (len(r) for r in backtick_runs)
    longest_run = max(lengths, default=0)
    fence = "`" * max(MIN_FENCE_LENGTH, longest_run + 1)
    body = text.rstrip("\n")
    return f"{fence}text\n{body}\n{fence}"


