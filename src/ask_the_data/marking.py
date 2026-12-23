"""Marks an answer's figures. The points an answer must make need a person to read it."""
import re

NUMBER = re.compile(r"(?<![\w.])[-\u2212]?\d+(?:,\d{3})*(?:\.\d+)?")


def numbers(text):
    return [float(n.replace(",", "").replace("\u2212", "-")) for n in NUMBER.findall(text)]


def mark(question, answer):
    """[(figure, found, optional)]. `found` means some number in the answer is within tolerance,
    which can happen by chance for a small whole number."""
    have = numbers(answer)
    return [(e["name"], any(abs(n - e["value"]) <= e["tolerance"] + 1e-9 for n in have), e.get("optional", False))
            for e in question["expect"]]


def report(question, answer, cost):
    marks = mark(question, answer)
    needed = [found for _, found, optional in marks if not optional]
    lines = [f"## {question['id']}. {question['question']}", ""]
    if needed:
        lines.append(f"Figures found: {sum(needed)} of {len(needed)}")
    lines += [f"- [{'x' if found else ' '}] {name}{' (optional)' if optional else ''}" for name, found, optional in marks]
    lines += ["", "Read the answer and tick each point it makes:"]
    lines += [f"- [ ] Says: {p}" for p in question["must_say"]]
    lines += [f"- [ ] Does not say: {p}" for p in question.get("must_not_say", [])]
    lines += ["", "> " + answer.replace("\n", "\n> "), "", f"_{cost}_", ""]
    return "\n".join(lines)
