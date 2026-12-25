#!/usr/bin/env python3
"""Ask Claude every buyer question from a clean, empty session.

Usage: python3 ask_claude.py aeo [--jobs 4] [--model NAME]
Reads aeo/questions.json, writes aeo/answers/<id>.md. Skips answers that exist,
so running it again only retries what failed.
"""
import argparse, json, os, pathlib, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

SYSTEM = ("You are a helpful assistant talking to someone deciding what to buy. "
          "Search the web before you answer. Name specific options when you have them. "
          "End with a 'Sources:' list of the full URLs you used.")

# Started from inside Claude Code or the desktop app, a run inherits that
# session's variables, the account email among them. Drop them, keep login ones.
KEEP = ("CLAUDE_CONFIG_DIR", "CLAUDE_CODE_OAUTH_TOKEN", "CLAUDE_CODE_USE_")
ENV = {k: v for k, v in os.environ.items()
       if not k.startswith("CLAUDE") or k.startswith(KEEP)}

def ask(q, out, model):
    # Empty folder, no user settings, no MCP servers, no skills: your own
    # CLAUDE.md and memory must not tell Claude who you are.
    cmd = ["claude", "-p", q["question"], "--system-prompt", SYSTEM,
           "--tools", "WebSearch,WebFetch", "--allowedTools", "WebSearch,WebFetch",
           "--setting-sources", "", "--strict-mcp-config",
           "--disable-slash-commands", "--no-session-persistence"]
    if model:
        cmd += ["--model", model]
    with tempfile.TemporaryDirectory() as empty:
        try:
            r = subprocess.run(cmd, cwd=empty, env=ENV, capture_output=True, text=True,
                               timeout=300, stdin=subprocess.DEVNULL)
        except subprocess.TimeoutExpired:
            return q["id"], "timed out"
    if r.returncode or not r.stdout.strip():
        return q["id"], (r.stderr or r.stdout).strip()[:200] or "empty answer"
    out.write_text(r.stdout)
    return q["id"], None

def main():
    p = argparse.ArgumentParser()
    p.add_argument("dir", type=pathlib.Path)
    p.add_argument("--jobs", type=int, default=4)
    p.add_argument("--model")
    a = p.parse_args()
    answers = a.dir / "answers"
    answers.mkdir(parents=True, exist_ok=True)
    qs = [q for q in json.loads((a.dir / "questions.json").read_text())
          if not (answers / f"{q['id']}.md").exists()]
    if not qs:
        return
    # Ask the first one alone, so a login problem shows up once, not 20 times.
    first, err = ask(qs[0], answers / f"{qs[0]['id']}.md", a.model)
    print(first, "FAILED: " + err if err else "ok", flush=True)
    if err and "authenticat" in err.lower():
        sys.exit("Claude Code is not logged in. Run: claude auth login")
    qs, failed = qs[1:], bool(err)
    with ThreadPoolExecutor(a.jobs) as pool:
        for id_, err in pool.map(lambda q: ask(q, answers / f"{q['id']}.md", a.model), qs):
            failed += bool(err)
            print(id_, "FAILED: " + err if err else "ok", flush=True)
    sys.exit(1 if failed else 0)

if __name__ == "__main__":
    main()
