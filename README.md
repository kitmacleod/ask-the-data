# Ask the data: stage 1

A small Python library for UK National River Flow Archive (NRFA) data, and ten
test questions with worked answers. The analyst built in stage 2 will call this
library and be marked against these questions.

## Run it in the browser with GitHub Codespaces

Nothing is installed on your own computer.

1. On the repository's GitHub page, choose **Code**, then **Codespaces**, then **Create codespace on main**.
2. Wait for setup to finish. It installs Python, the library and the test tools.
3. In the terminal, run:

       pytest            # offline tests, a few seconds
       pytest -m live    # tests against the NRFA API, about two minutes

4. When you finish, stop the codespace from https://github.com/codespaces so it doesn't use up the free allowance.

**Claude API key (stage 2 only).** Add it at https://github.com/settings/codespaces as a
secret named `ANTHROPIC_API_KEY`, and give this repository access. Never put the key in a
file or a commit. If a codespace is already running, restart it to pick up the secret.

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
