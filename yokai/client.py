from openai import APIConnectionError, AuthenticationError, BadRequestError, Omit, OpenAI

from .tool import TOOL_SCHEMAS, format_tool_call, run_tool
from .utils import typename


# all arrive as BadRequestError, told apart only by these markers in their detail
CONTEXT_FULL_MARKER = "maximum context length"
MODEL_NOT_SERVED_MARKER = "Model not found"
UNKNOWN_THINKING_LEVEL_MARKER = "Unexpected reasoning effort"

CONTEXT_FULL_MESSAGE = """
The conversation is too long for the model's context window.
Start a new one with: ai.reset()
""".strip()

MODEL_NOT_SERVED_FIX = "Choose another model or server with model= or url= when creating YokAI."
UNKNOWN_THINKING_LEVEL_FIX = "Choose another thinking level with thinking= when creating YokAI."

THINKING_OFF = "off"

# getting the model list should not block too long as it is
# only used for an error message or the context usage
MODEL_LIST_TIMEOUT = 5 # seconds

TOKEN_MISSING_TEMPL = """
The server at {url} did not accept a request without a token. Store one for it with:
    from yokai import store_token
    store_token("{url}")
""".strip()

TOKEN_REJECTED_TEMPL = """
The server at {url} rejected YokAI's token. Store a valid one with:
    from yokai import store_token
    store_token("{url}")
or, if the server needs no token, remove it with:
    from yokai import remove_token
    remove_token("{url}")
""".strip()


def make_client(url):
    """
    Returns an OpenAI client that holds no (real) key.
    The openai package refuses to build a client without a key.
    The dummy key is never sent as every request sets the proper header or omits it entirely.
    """
    return OpenAI(base_url=url, api_key="dummy")



class AuthorizedClient:
    """
    The client as one question uses it:
    every request carries the question's Authorization header,
    Bearer <token>, or none at all without a token, so that the server decides.
    The header replaces the client's key, also through with_options.
    """

    def __init__(self, client, token):
        self.client = client
        self.has_token = token is not None
        # Omit() drops the header, so the dummy key is not sent
        authorization = Omit() if token is None else f"Bearer {token}"
        self.headers = {"Authorization": authorization}

    def create_completion(self, **request):
        completions = self.client.chat.completions
        return completions.create(**request, extra_headers=self.headers)

    def list_models(self, **options):
        configured_client = self.client.with_options(**options)
        return configured_client.models.list(extra_headers=self.headers)



def request_answer(
        client, model, thinking,
        earlier_messages, question_messages,
        namespace, plugins, frontend
    ):
    """
    Runs the tool loop:
    requests again after each response with tool calls,
    running the calls against `namespace` with `plugins` and showing them on `frontend`,
    until the model answers.
    `thinking` defines the thinking level.
    `earlier_messages` are the system prompt and the conversation.
    Appends the raw messages (thinking output included) to `question_messages`,
    so that they hold the tool calls and results even if a request fails,
    and returns the answer and the usage of its response.
    """
    thinking_options = make_thinking_options(thinking)
    while True:
        messages = earlier_messages + question_messages
        message, usage = request_message(client, model, thinking_options, messages)
        question_messages.append(message)
        tool_calls = message.get("tool_calls")
        if not tool_calls:
            return message, usage
        for call in tool_calls:
            result = run_tool_call(namespace, plugins, frontend, call)
            question_messages.append(result)


def make_thinking_options(thinking):
    """
    Returns the chat template options for the thinking level:
    Passed through unchanged as reasoning_effort, unless it is
    - None (the server decides),
    - True (on, the server decides how much),
    - False or case-insensitive THINKING_OFF (off).
    True and False are tested by identity, so that 1 and 0 are passed through, too.
    preserve_thinking is always off, as the thinking output is never sent back.
    """
    options = {"preserve_thinking": False}
    if thinking is None:
        return options
    if thinking is False or isinstance(thinking, str) and thinking.casefold() == THINKING_OFF:
        options["enable_thinking"] = False
        return options
    options["enable_thinking"] = True
    if thinking is True:
        return options
    options["reasoning_effort"] = thinking
    return options


def request_message(client, model, thinking_options, messages):
    """
    Returns the raw assistant message as a dict, thinking output included,
    and the response's usage.
    The thinking output in messages is never sent back to the model.
    """
    messages = without_thinking(messages)
    # the openai package knows no chat_template_kwargs:
    # extra_body adds it to the top level of the request's body
    extra_body = {"chat_template_kwargs": thinking_options}
    response = client.create_completion(
        model=model, messages=messages, tools=TOOL_SCHEMAS, extra_body=extra_body
    )
    message = response.choices[0].message
    return message.model_dump(exclude_none=True), response.usage


def run_tool_call(namespace, plugins, frontend, call):
    function = call["function"]
    tool_name = function["name"]
    arguments = function["arguments"]
    frontend.show_tool_call(format_tool_call(tool_name, arguments))
    result = run_tool(namespace, tool_name, arguments, plugins)
    return {"role": "tool", "tool_call_id": call["id"], "content": result}


def without_thinking(messages):
    return [strip_thinking(m) for m in messages]


def strip_thinking(message):
    """
    Keeps only the content and tool calls of an assistant message,
    dropping the thinking output (i.e., vLLM's reasoning field).
    """
    if message["role"] != "assistant":
        return message
    stripped = {"role": "assistant", "content": message.get("content")}
    tool_calls = message.get("tool_calls")
    if tool_calls:
        stripped["tool_calls"] = tool_calls
    return stripped


def describe_error(exc, client, url, model):
    if isinstance(exc, AuthenticationError):
        return describe_authentication_error(client, url)
    if isinstance(exc, APIConnectionError): # includes timeouts (APITimeoutError)
        return f"YokAI cannot reach the server at {url}: {exc}"
    detail = read_error_detail(exc)
    description = f"{typename(exc)}: {detail}"
    if isinstance(exc, BadRequestError):
        if CONTEXT_FULL_MARKER in detail:
            return CONTEXT_FULL_MESSAGE
        if MODEL_NOT_SERVED_MARKER in detail:
            return describe_model_not_served(client, url, model)
        if UNKNOWN_THINKING_LEVEL_MARKER in detail:
            return f"{description}\n{UNKNOWN_THINKING_LEVEL_FIX}"
    return description


def describe_authentication_error(client, url):
    templ = TOKEN_REJECTED_TEMPL if client.has_token else TOKEN_MISSING_TEMPL
    return templ.format(url=url)


def read_error_detail(exc):
    """
    The server's gateway answers errors with {"detail": …},
    which the openai package leaves out of str(exc).
    """
    try:
        return str(exc.body["detail"])
    except (AttributeError, KeyError, TypeError):
        return str(exc)


def describe_model_not_served(client, url, model):
    lines = [f'The server at {url} does not serve the model "{model}".']
    served_models = read_served_models(client)
    if served_models:
        lines.append("It serves: " + ", ".join(served_models))
    lines.append(MODEL_NOT_SERVED_FIX)
    return "\n".join(lines)


def read_served_models(client):
    """
    Returns the IDs of the models the server serves or None if the model list cannot be read.
    """
    try:
        models = list_models_quickly(client)
        return [m.id for m in models]
    # the list only adds to the message: no failure may replace the error being reported
    except Exception:
        return None


def read_window_size(client, model):
    """
    Returns the size of the model's context window,
    max_model_len from the extra fields in the model list,
    or None if the list lacks the model or the model lacks max_model_len.
    Raises what reading the model list raises.
    """
    for m in list_models_quickly(client):
        if m.id == model:
            me = m.model_extra or {}
            return me.get("max_model_len")
    return None


def list_models_quickly(client):
    return client.list_models(timeout=MODEL_LIST_TIMEOUT, max_retries=0)


