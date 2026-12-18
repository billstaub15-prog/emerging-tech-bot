"""News and earnings brief for the stocks the weekly strategy holds or is about to buy.

Runs the copied day-trader-skill tools (.claude/skills): Yahoo Finance headlines always,
SEC 8-K filings and earnings tables only when SEC_USER_AGENT is set.
Usage: python weekly_brief.py [TICKER ...]   (default: this week's targets and next-in-line names)
"""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SK = ROOT / ".claude" / "skills"


def tickers_from_dashboard():
    d = json.loads((ROOT / "dashboard" / "data.json").read_text())
    names = list(d.get("targets", {})) + [w["t"] for w in d.get("watch", [])]
    return list(dict.fromkeys(names + ["QQQ"]))


def run(args):
    print("$", " ".join(args[1:]), flush=True)
    return subprocess.run(args, cwd=ROOT).returncode


if __name__ == "__main__":
    tickers = sys.argv[1:] or tickers_from_dashboard()
    sec = bool(os.environ.get("SEC_USER_AGENT"))
    news = [sys.executable, str(SK / "trader-news" / "news.py"), "--tickers", *tickers, "--hours", "96", "--all"]
    run(news if sec else news + ["--no-sec"])
    stocks = [t for t in tickers if t != "QQQ"]
    if sec and stocks:
        run([sys.executable, str(SK / "trader-analyst" / "facts.py"), *stocks])
    elif not sec:
        print("\nSEC filings and earnings tables skipped: set SEC_USER_AGENT to turn them on.")
