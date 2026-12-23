"""The analyst with a stand-in for the model, so these cost nothing."""
import json

import pytest

from ask_the_data import cli, models
from ask_the_data.agent import MAX_CALLS, ask
from ask_the_data.budget import Budget, OutOfAllowance
from ask_the_data.marking import mark, numbers
from ask_the_data.runner import run_script, shorten

MODEL = models.MODELS["gpt-oss-120b"]


def says(text, usage=(1000, 100)):
    return {"choices": [{"message": {"content": text}}],
            "usage": {"prompt_tokens": usage[0], "completion_tokens": usage[1]}}


def runs(code, arguments=None, name="run_python"):
    arguments = json.dumps({"code": code}) if arguments is None else arguments
    reply = says(None)
    reply["choices"][0]["message"]["tool_calls"] = [
        {"id": "c1", "type": "function", "function": {"name": name, "arguments": arguments}}]
    return reply


class Script:
    """Gives the prepared replies in order and remembers what it was sent."""

    def __init__(self, *replies):
        self.replies, self.sent = list(replies), []

    def __call__(self, model, messages, tools, max_tokens):
        self.sent.append((json.loads(json.dumps(messages)), tools))
        return self.replies.pop(0) if len(self.replies) > 1 else self.replies[0]


@pytest.fixture
def budget(tmp_path):
    return Budget(tmp_path / "used.json")


def test_script_output_goes_back_to_the_model_and_everything_is_saved(tmp_path, budget):
    chat = Script(runs("print(6 * 7); open('chart.png', 'w').close()"), says("It is 42."))
    r = ask("What?", MODEL, budget, tmp_path / "a", chat=chat)
    assert r.finished and r.answer == "It is 42."
    assert chat.sent[1][0][-1] == {"role": "tool", "tool_call_id": "c1", "content": "42\n"}
    answer = (tmp_path / "a/answer.md").read_text()
    assert "It is 42." in answer and "chart.png" in answer and "National River Flow Archive" in answer
    assert "6 * 7" in (tmp_path / "a/script.py").read_text()


def test_model_sees_the_error_and_the_last_working_script_is_kept(tmp_path, budget):
    chat = Script(runs("print('good')"), runs("1 / 0"), says("Done."))
    r = ask("What?", MODEL, budget, tmp_path / "a", chat=chat)
    assert "ZeroDivisionError" in chat.sent[2][0][-1]["content"]
    assert [s["worked"] for s in r.scripts] == [True, False]
    assert "good" in (tmp_path / "a/script.py").read_text()


@pytest.mark.parametrize("bad", [runs("", arguments="{not json"), runs("", arguments="[]"), runs("x", name="other")])
def test_badly_formed_tool_calls_are_explained_to_the_model(tmp_path, budget, bad):
    chat = Script(bad, says("Done."))
    assert ask("What?", MODEL, budget, tmp_path / "a", chat=chat).finished
    assert "did not run" in chat.sent[1][0][-1]["content"]


def test_model_that_never_answers_is_stopped(tmp_path, budget):
    chat = Script(runs("print(1)"))
    r = ask("What?", MODEL, budget, tmp_path / "a", chat=chat)
    assert len(chat.sent) == MAX_CALLS and chat.sent[-1][1] is None
    assert not r.finished and "No answer" in (tmp_path / "a/answer.md").read_text()


def test_neurons_match_cloudflares_prices(tmp_path, budget):
    ask("What?", MODEL, budget, tmp_path / "a", chat=Script(says("Hi", usage=(1_000_00, 10_000))))
    assert budget.used() == pytest.approx(3181.8 + 681.82)


def test_stops_before_a_call_that_could_pass_the_allowance(tmp_path, budget):
    budget.add(9_990)
    chat = Script(says("Hi"))
    with pytest.raises(OutOfAllowance):
        ask("What?", MODEL, budget, tmp_path / "a", chat=chat)
    assert chat.sent == []


@pytest.mark.parametrize("usage", ["missing", "lost"])
def test_unknown_cost_is_counted_at_its_highest(tmp_path, budget, usage):
    def chat(*_):
        if usage == "lost":
            raise models.LostReply("timed out")
        reply = says("Hi")
        del reply["usage"]
        return reply
    try:
        ask("What?", MODEL, budget, tmp_path / "a", chat=chat)
    except models.ModelError:
        pass
    assert budget.used() > 250


def test_allowance_starts_again_each_day(tmp_path, budget, monkeypatch):
    budget.add(500)
    monkeypatch.setattr(Budget, "_today", staticmethod(lambda: "2099-01-01"))
    assert budget.used() == 0


def test_scripts_do_not_get_the_keys(tmp_path, monkeypatch):
    monkeypatch.setenv("CLOUDFLARE_API_TOKEN", "secret-value")
    monkeypatch.setenv("GITHUB_TOKEN", "secret-value")
    worked, out = run_script("import os, nrfa_tools; print(dict(os.environ))", tmp_path)
    assert worked and "secret-value" not in out


def test_slow_scripts_are_stopped(tmp_path):
    worked, out = run_script("import time; print('hi', flush=True); time.sleep(30)", tmp_path, timeout=2)
    assert not worked and "hi" in out and "Stopped after 2 seconds" in out


def test_long_output_is_cut():
    assert len(shorten("x" * 100_000)) < 4_200 and shorten("short") == "short"


def test_missing_token_gives_a_plain_message(monkeypatch):
    monkeypatch.setenv("CLOUDFLARE_ACCOUNT_ID", "abc")
    monkeypatch.delenv("CLOUDFLARE_API_TOKEN", raising=False)
    with pytest.raises(models.ModelError, match="CLOUDFLARE_API_TOKEN is not set"):
        models.chat(MODEL, [], None, 10)


def test_marking():
    q = {"expect": [{"name": "a", "value": 2549, "tolerance": 10}, {"name": "b", "value": 0.01, "tolerance": 0.005},
                    {"name": "c", "value": 7.58, "tolerance": 0.05, "optional": True}]}
    assert mark(q, "It was 2,549.5 mm; Q95 was 7.9.") == [("a", True, False), ("b", False, False), ("c", False, True)]
    assert numbers("Q95 is 7.58 (station 39001), \u22123.2") == [7.58, 39001, -3.2]


def test_test_run_writes_marks(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cli, "ask", lambda q, m, b, folder, show: ask(q, m, b, folder, chat=Script(says("218 and 7.58"))))
    cli.main(["--test", "q01", "--runs", str(tmp_path)])
    marks = next(tmp_path.glob("*-test/marks.md")).read_text()
    assert "Figures found: 2 of 2" in marks and "- [ ] Says: The record runs" in marks
