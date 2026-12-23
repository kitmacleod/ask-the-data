"""Write questions.md from questions.json, so the two can't drift apart."""
import json
from pathlib import Path

here = Path(__file__).parent
out = ["# Ten test questions", "", "The analyst passes a question when every figure is within tolerance and every point is made.",
       "The figures come from `worked_answers.py`, which doesn't use the library.", ""]
for q in json.loads((here / "questions.json").read_text()):
    out += [f"## {q['id'][1:].lstrip('0')}. {q['question']}", "", f"*{q['tests']}*", ""]
    if q["expect"]:
        out += ["| Figure | Answer | Tolerance |", "|---|---|---|"]
        out += [f"| {e['name']}{' (optional)' if e.get('optional') else ''} | {e['value']} | ±{e['tolerance']} |" for e in q["expect"]] + [""]
    out += ["Must say:", ""] + [f"- {m}" for m in q["must_say"]] + [""]
    if q.get("must_not_say"):
        out += ["Must not say:", ""] + [f"- {m}" for m in q["must_not_say"]] + [""]
out += ["Data from the UK National River Flow Archive", ""]
(here / "questions.md").write_text("\n".join(out))
