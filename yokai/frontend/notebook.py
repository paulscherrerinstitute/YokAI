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

PRE_STYLE = "margin: 0"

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

    def show_tool_call(self, text):
        # called only inside progress(), so progress_area is set
        self.progress_area.add_tool_call(text)

    def show_context_usage(self, text, level):
        color = CONTEXT_USAGE_COLORS[level]
        self.progress_area.add_context_usage(text, color)

    def show_answer(self, text):
        display.display(display.Markdown(text))

    def show_error(self, text):
        text_block = make_text_block(text)
        display.display(display.Markdown(text_block))



class ProgressArea:
    """
    One output area, updated in place through its display ID:
    A head line above the tool-call lines,
    all in one HTML <pre>, so that the lines keep their font and size throughout.
    The head is the status, with a spinner, while the question runs,
    none once it ends, and the context usage once the question is answered.
    """

    def __init__(self, status):
        self.display_id = uuid4().hex
        self.head = StatusLine(status)
        self.tool_call_lines = []
        display.display(self.make_lines(), display_id=self.display_id)

    def add_tool_call(self, text):
        self.tool_call_lines.append(Line(text))
        self.update()

    def end(self):
        self.head = None
        self.update()

    def add_context_usage(self, text, color):
        self.head = ContextUsageLine(text, color)
        self.update()

    def update(self):
        display.update_display(self.make_lines(), display_id=self.display_id)

    def make_lines(self):
        lines = self.tool_call_lines
        if self.head is not None:
            lines = [self.head, *lines]
        if lines:
            # add an empty line to set the progress apart from the answer
            lines = [*lines, Line()]
        return Lines(lines)



class Lines:
    """
    Lines as HTML in one <pre> and as plain text for front ends that show no HTML
    """

    def __init__(self, lines):
        self.lines = lines

    def __repr__(self):
        return "\n".join(line.text for line in self.lines)

    def _repr_html_(self):
        content = "\n".join(line.to_html() for line in self.lines)
        return make_pre(content)



class Line:
    """
    A line as plain text and escaped HTML.
    An empty line by default (uses a single space to be rendered).
    """

    def __init__(self, text=" "):
        self.text = text

    def to_html(self):
        return html.escape(self.text)



class StatusLine(Line):
    """
    The status, with a spinner before it, in HTML
    """

    def to_html(self):
        text = super().to_html()
        return f"{SPINNER_STYLE}{SPINNER} {text}"



class ContextUsageLine(Line):
    """
    The context usage line, in HTML, in its color if it has one
    """

    def __init__(self, text, color):
        super().__init__(text)
        self.color = color

    def to_html(self):
        text = super().to_html()
        if self.color is None:
            return text
        return f'<span style="color: {self.color}">{text}</span>'



def make_pre(content):
    """
    A <pre> around content, already HTML, without margins:
    JupyterLab gives a <pre> directly in an output 1.5em above and below and 2em at the sides,
    and these add up between outputs.
    """
    return f'<pre style="{PRE_STYLE}">{content}</pre>'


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


