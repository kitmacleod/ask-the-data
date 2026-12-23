# Ask the data

Ask a question about UK rivers in plain English. A model writes a Python script,
the script runs on National River Flow Archive (NRFA) data, and you get a
plain-English answer with the script and usually a chart.

- `src/nrfa_tools`: the river flow library that the scripts use.
- `src/ask_the_data`: the analyst.
- `questions`: ten test questions with worked answers, for marking it.

## Run it in the browser with GitHub Codespaces

Nothing is installed on your own computer.

1. On the repository's GitHub page, choose **Code**, then **Codespaces**, then **Create codespace on main**.
2. Wait for setup to finish. It installs Python, the library and the test tools.
3. In the terminal, run:

       pytest            # offline tests, a few seconds
       pytest -m live    # tests against the NRFA API, about two minutes

4. When you finish, stop the codespace from https://github.com/codespaces so it doesn't use up the free allowance.

## Ask a question

The analyst uses Cloudflare Workers AI, which runs open models and gives every
account 10,000 "neurons" (its unit of cost) free each day.

**Set up once**

1. Open [Workers AI in the Cloudflare dashboard](https://dash.cloudflare.com/?to=/:account/ai/workers-ai), choose **Use REST API**, then **Create a Workers AI API Token**. Copy the token and the account ID.
2. At https://github.com/settings/codespaces add two secrets, `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID`, and give this repository access to both. Never put the token in a file or a commit.
3. If a codespace is already running, stop it and start it again to pick up the secrets.

**Then**

    python -m ask_the_data "What are the Q5 and Q95 of the Thames at Kingston?"
    python -m ask_the_data --test q01 q05    # some test questions
    python -m ask_the_data --test            # all ten

Each answer gets a folder in `runs` with `answer.md`, `script.py`, `chart.png` if
there is one, and `log.json`, which holds everything sent to and from the model. A
test also writes `marks.md`: figures are checked for you, and you tick the points
the answer makes.

### What happens when you ask

1. Your question goes to the model with instructions and a description of the library (`prompt.py`).
2. The model replies with a script. `runner.py` runs it in your codespace, not on Cloudflare.
3. What the script prints goes back to the model, which fixes the script, runs another or answers (`agent.py`).

### What it costs

The model remembers nothing between calls, so **every call sends the whole
conversation again**. Cost therefore grows with the number of calls, the length of
the instructions and how much the scripts print. That is why printed output is cut to
4,000 characters and a question is limited to 8 calls. The program shows the neurons
for each call.

It stops before a call that could go past 10,000 neurons in a day. It only counts its
own use, on this computer: the Workers AI page in the dashboard has the true total. On
Cloudflare's Free plan, calls past the allowance fail; on the Workers Paid plan they are billed.

### Changing the model

`--model gemma-4-26b` uses a model with cheaper neurons. `--model claude-haiku` is set
up but untested, and needs paid Claude API credits in `ANTHROPIC_API_KEY`. The daily limit
doesn't cover it. To add another, add a line to `MODELS` in `models.py`.

### Safety

The model's script runs as a separate process, with a time limit and without your
keys in its settings. It isn't sealed off: it can use the internet and read files
in the codespace. Use it for your own questions only. Opening it to other people needs
a proper sandbox.

## Run it on a computer with Python 3.11 or later

    python -m venv .venv
    . .venv/bin/activate            # Windows: .venv\Scripts\activate
    pip install -e ".[dev]"

Example:

    import nrfa_tools as nt
    r = nt.daily_flow(39001, naturalised=True)
    print(r.summary())
    print(nt.exceedance_flow(r, 95))

## What the library guards against

- **Hidden gaps.** The API leaves missing days out. `Record.values` puts them back as NaN.
- **Gauged or naturalised.** The summary always names the series.
- **Quality flags.** Estimated and suspect values are kept and counted.
- **Rejected peaks.** Annual maxima that NRFA rejects are left out and listed.
- **Impossible runoff.** `largest_runoff` marks catchments whose runoff is more than their rainfall.
- **Mismatched periods.** NRFA's published statistics can stop before the daily record. `compare_with_published` uses NRFA's period.
- **Dates outside the record.** These raise `NoData`, never an empty or zero answer.

## Data licence

No NRFA data is stored here, apart from calculated answers to the test questions.
The library keeps API replies for 24 hours in a temporary folder, then deletes
them the next time it starts. The licence allows 30 days at most. Credit every
output: "Data from the UK National River Flow Archive".
