"""python -m ask_the_data "your question" """
import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

from .agent import ask
from .budget import FREE_NEURONS_PER_DAY, Budget, OutOfAllowance
from .marking import report
from .models import DEFAULT_MODEL, MODELS, ModelError


def main(argv=None):
    p = argparse.ArgumentParser(prog="ask_the_data", description="Ask a question about UK river flows.")
    p.add_argument("question", nargs="?", help="the question, in quotes")
    p.add_argument("--model", choices=MODELS, default=DEFAULT_MODEL)
    p.add_argument("--test", nargs="*", metavar="ID", help="run the test questions, or only those named, such as q01 q05")
    p.add_argument("--questions", default="questions/questions.json", help="where the test questions are")
    p.add_argument("--runs", default="runs", help="folder for answers")
    p.add_argument("--limit", type=int, default=FREE_NEURONS_PER_DAY, help="most neurons to use in a day")
    args = p.parse_args(argv)
    if (args.question is None) == (args.test is None):
        p.error("give a question in quotes, or --test")

    runs, model = Path(args.runs), MODELS[args.model]
    budget = Budget(runs / "neurons-used.json", args.limit)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    try:
        if args.test is None:
            slug = re.sub(r"[^a-z0-9]+", "-", args.question.lower()).strip("-")[:40]
            r = ask(args.question, model, budget, runs / f"{stamp}-{slug}", show=print)
            print(f"\n{r.answer or 'No answer was reached.'}\n\n{r.cost()}\nSaved in {r.folder}")
        else:
            _test(args, model, budget, runs / f"{stamp}-test")
    except (ModelError, OutOfAllowance) as e:
        sys.exit(str(e))
    finally:
        if model.neurons_in is not None:
            print(f"Free allowance used today by this program: {budget.used():,.0f} of {args.limit:,} neurons")


def _test(args, model, budget, folder):
    questions = json.loads(Path(args.questions).read_text(encoding="utf-8"))
    unknown = set(args.test) - {q["id"] for q in questions}
    if unknown:
        sys.exit(f"No test question called {', '.join(sorted(unknown))}")
    folder.mkdir(parents=True, exist_ok=True)
    marks = folder / "marks.md"
    marks.write_text(f"# Test of {model.name}\n\n", encoding="utf-8")
    for q in questions:
        if args.test and q["id"] not in args.test:
            continue
        print(f"\n{q['id']}: {q['question']}")
        r = ask(q["question"], model, budget, folder / q["id"], show=print)
        # Written after each question, so stopping early keeps what was done
        with marks.open("a", encoding="utf-8") as f:
            f.write(report(q, r.answer or "(no answer)", r.cost()) + "\n")
    print(f"\nMarks are in {marks}")
