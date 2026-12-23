"""The loop: ask the model, run the script it writes, show it the output, repeat until it answers."""
import json
from dataclasses import dataclass, field
from pathlib import Path

from nrfa_tools import ACKNOWLEDGEMENT

from . import models
from .prompt import SYSTEM, TOOLS
from .runner import run_script, shorten

MAX_CALLS = 8
MAX_TOKENS = 4000  # for one reply, including the model's hidden reasoning


@dataclass
class Result:
    question: str
    model: str
    folder: Path
    answer: str = ""
    finished: bool = False
    calls: list = field(default_factory=list)  # tokens and neurons for each call
    scripts: list = field(default_factory=list)  # each script and whether it worked

    @property
    def neurons(self):
        return sum(c["neurons"] for c in self.calls)

    def cost(self):
        t_in, t_out = (sum(c[k] for c in self.calls) for k in ("tokens_in", "tokens_out"))
        return (f"{len(self.calls)} calls to {self.model}, {t_in:,} tokens in, {t_out:,} tokens out, "
                f"{self.neurons:,.0f} neurons")


def _code_from(call):
    """The script inside a tool call. Models sometimes get the format wrong."""
    function = call.get("function") or {}
    if function.get("name") != "run_python":
        raise ValueError(f"There is no tool called {function.get('name')!r}. Use run_python.")
    arguments = function.get("arguments")
    if isinstance(arguments, str):
        arguments = json.loads(arguments)
    code = arguments.get("code") if isinstance(arguments, dict) else None
    if not isinstance(code, str) or not code.strip():
        raise ValueError('Send the script as {"code": "..."}.')
    return code


def _call(model, messages, tools, budget, chat):
    # The bill isn't known until the reply arrives, so first allow for the dearest it could be
    most_in = len(json.dumps([messages, tools])) / 3
    most = model.neurons(most_in, MAX_TOKENS)
    budget.check(most)
    try:
        reply = chat(model, messages, tools, MAX_TOKENS)
    except models.LostReply:
        budget.add(most)  # it may have been charged, so assume it was
        raise
    usage = reply.get("usage") or {}
    t_in, t_out = usage.get("prompt_tokens"), usage.get("completion_tokens")
    known = t_in is not None and t_out is not None
    neurons = model.neurons(t_in, t_out) if known else most
    budget.add(neurons)
    return reply, {"tokens_in": t_in or 0, "tokens_out": t_out or 0, "neurons": neurons, "usage_reported": known}


def ask(question, model, budget, folder, chat=models.chat, run=run_script, show=lambda text: None):
    """Answer one question. Writes answer.md, script.py, log.json and usually chart.png into `folder`."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    result = Result(question, model.name, folder)
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": question}]
    try:
        for n in range(1, MAX_CALLS + 1):
            last = n == MAX_CALLS
            if last:
                messages.append({"role": "user", "content": "Stop running scripts. Answer now from what you have, and "
                                                            "say plainly if something could not be worked out."})
            reply, cost = _call(model, messages, None if last else TOOLS, budget, chat)
            result.calls.append(cost)
            try:
                message = reply["choices"][0]["message"]
            except (KeyError, IndexError, TypeError):
                raise models.ModelError(f"{model.name}: unexpected reply: {json.dumps(reply)[:300]}") from None
            text, wanted = message.get("content") or "", message.get("tool_calls") or []
            show(f"Call {n}: {cost['tokens_in']:,} tokens in, {cost['tokens_out']:,} out, {cost['neurons']:,.0f} neurons")
            if last or not wanted:
                if text.strip():
                    result.answer, result.finished = text.strip(), True
                    break
                messages.append({"role": "user", "content": "Your reply was empty. Run a script or give the answer."})
                continue
            messages.append({"role": "assistant", "content": text, "tool_calls": wanted})
            for call in wanted:
                try:
                    code = _code_from(call)
                except ValueError as e:
                    output = f"The script did not run. {e}"
                else:
                    show("  running a script")
                    worked, output = run(code, folder)
                    result.scripts.append({"code": code, "worked": worked, "output": output})
                    show("  it worked" if worked else "  it failed, so the model will see the error")
                    output = shorten(output) or "The script printed nothing. Print the results you need."
                messages.append({"role": "tool", "tool_call_id": call.get("id", ""), "content": output})
    finally:
        _save(result, messages)
    return result


def _save(result, messages):
    folder = result.folder
    good = [s for s in result.scripts if s["worked"]]
    if good:
        (folder / "script.py").write_text(good[-1]["code"], encoding="utf-8")
    parts = [f"# {result.question}", result.answer or "No answer was reached. See log.json."]
    if (folder / "chart.png").exists():
        parts.append("![Chart](chart.png)")
    parts += [ACKNOWLEDGEMENT, f"_{result.cost()}. The script is in script.py._"]
    (folder / "answer.md").write_text("\n\n".join(parts) + "\n", encoding="utf-8")
    (folder / "log.json").write_text(json.dumps(
        {"question": result.question, "model": result.model, "finished": result.finished, "neurons": result.neurons,
         "calls": result.calls, "scripts": result.scripts, "messages": messages}, indent=1), encoding="utf-8")
