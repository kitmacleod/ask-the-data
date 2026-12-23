"""Runs a script the model wrote.

This is a separate process with a time limit and without your keys in its settings.
It is NOT a sealed sandbox: the script can still read files and use the internet as
you can. That is acceptable in a throwaway codespace with your own questions, but not
for questions from strangers, which need a real sandbox.
"""
import os
import subprocess
import sys
from pathlib import Path

# Only these settings are passed on, so keys and tokens are left behind
KEEP = ("PATH", "HOME", "LANG", "LC_ALL", "TMPDIR", "TEMP", "TMP", "SYSTEMROOT", "VIRTUAL_ENV", "NRFA_CACHE_DIR",
        "HTTPS_PROXY", "https_proxy", "NO_PROXY", "no_proxy", "SSL_CERT_FILE", "REQUESTS_CA_BUNDLE")


def run_script(code, folder, timeout=600):
    """Run `code` inside `folder`. Returns (worked, everything it printed)."""
    folder = Path(folder)
    script = folder / "script.py"
    script.write_text(code, encoding="utf-8")
    env = {k: os.environ[k] for k in KEEP if k in os.environ}
    env.update(MPLBACKEND="Agg", PYTHONIOENCODING="utf-8")
    try:
        done = subprocess.run([sys.executable, script.name], cwd=folder, env=env, timeout=timeout,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired as e:
        return False, (e.stdout or b"").decode("utf-8", "replace") + f"\nStopped after {timeout} seconds."
    return done.returncode == 0, done.stdout.decode("utf-8", "replace")


def shorten(text, limit=4000):
    """Everything printed is sent back to the model and paid for, so cut long output in the middle."""
    if len(text) <= limit:
        return text
    half = limit // 2
    return f"{text[:half]}\n... {len(text) - limit} characters left out: print less ...\n{text[-half:]}"
