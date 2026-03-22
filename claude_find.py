#!/usr/bin/env python3
import json
import os
import sys
import subprocess
from pathlib import Path
from thefuzz import fuzz

PROJECTS_DIR = Path.home() / ".claude" / "projects"
MAX_USER_MSGS = 5
TOP_N = 10


def extract_text(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, dict) and block.get("type") == "text":
                parts.append(block.get("text", ""))
        return " ".join(parts)
    return ""


def index_session(path):
    session_id = None
    cwd = None
    slug = None
    timestamp = None
    last_timestamp = None
    user_msgs = []

    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except Exception:
        return None

    for i, raw in enumerate(lines):
        raw = raw.strip()
        if not raw:
            continue
        try:
            obj = json.loads(raw)
        except json.JSONDecodeError:
            continue

        if i == 0 and "timestamp" in obj:
            timestamp = obj["timestamp"]

        if "timestamp" in obj:
            last_timestamp = obj["timestamp"]

        if not session_id and "sessionId" in obj:
            session_id = obj["sessionId"]

        if not cwd and "cwd" in obj:
            cwd = obj["cwd"]

        if not slug and "slug" in obj:
            slug = obj["slug"]

        if (
            obj.get("type") == "user"
            and not obj.get("isMeta", False)
            and len(user_msgs) < MAX_USER_MSGS
        ):
            msg = obj.get("message", {})
            if isinstance(msg, dict):
                text = extract_text(msg.get("content", ""))
                if text.strip():
                    user_msgs.append(text.strip())

    if len(user_msgs) < 2:
        return None

    return {
        "session_id": session_id or path.stem,
        "cwd": cwd or "",
        "slug": slug or "",
        "timestamp": timestamp or "",
        "last_timestamp": last_timestamp or "",
        "user_messages": " ".join(user_msgs),
        "first_msg": user_msgs[0] if user_msgs else "",
    }


def load_sessions():
    if not PROJECTS_DIR.exists():
        print(f"warn: {PROJECTS_DIR} doesn't exist", file=sys.stderr)
        return []

    sessions = []
    for jsonl in PROJECTS_DIR.rglob("*.jsonl"):
        s = index_session(jsonl)
        if s:
            sessions.append(s)

    return sessions


def search(query, sessions):
    q = query.lower()
    scored = []
    for s in sessions:
        # First message is the clearest topic signal — weight it heavily
        first_score = fuzz.token_set_ratio(q, s["first_msg"].lower())
        # Full message history as secondary signal
        full_score = fuzz.partial_ratio(q, s["user_messages"].lower())
        score = int(first_score * 0.75 + full_score * 0.25)
        scored.append((score, s))

    # tiebreak: prefer older sessions (user is looking for past work, not recent ones)
    scored.sort(key=lambda x: (x[0], x[1]["last_timestamp"]), reverse=False)
    scored.sort(key=lambda x: x[0], reverse=True)
    return scored[:TOP_N]


def display(results):
    for i, (score, s) in enumerate(results, 1):
        date = s["last_timestamp"][:10] if s["last_timestamp"] else "unknown"
        cwd_display = s["cwd"] or "unknown"
        slug_display = s["slug"] or "(no slug)"
        preview = s["first_msg"][:140] + ("..." if len(s["first_msg"]) > 140 else "")
        sid = s["session_id"] or "unknown"

        print(f"\n[{i}] score={score}  {date}  {cwd_display}")
        print(f"    slug: {slug_display}")
        print(f'    "{preview}"')
        print(f"    session: {sid}")


def resume_session(cwd, session_id):
    cmd = f"cd {cwd} && claude --resume {session_id}"

    check = subprocess.run(
        ["osascript", "-e", 'application "iTerm2" is running'],
        capture_output=True,
        text=True,
    )
    iterm_running = check.stdout.strip().lower() == "true"

    if iterm_running:
        script = f"""
tell application "iTerm2"
    create window with default profile
    tell current session of current window
        write text "{cmd}"
    end tell
end tell
"""
    else:
        script = f"""
tell application "Terminal"
    do script "{cmd}"
    activate
end tell
"""

    subprocess.run(["osascript", "-e", script])


def main():
    if len(sys.argv) < 2:
        print("Usage: python claude_find.py <search query>")
        sys.exit(1)

    query = " ".join(sys.argv[1:])

    print("Indexing sessions...", end=" ", flush=True)
    sessions = load_sessions()
    print(f"{len(sessions)} sessions loaded.")

    if not sessions:
        print("No sessions found.")
        sys.exit(0)

    results = search(query, sessions)

    if not results:
        print("No matches.")
        sys.exit(0)

    display(results)

    print()
    try:
        choice = input(f"Select [1-{len(results)}] or q to quit: ").strip()
    except (KeyboardInterrupt, EOFError):
        print()
        sys.exit(0)

    if choice.lower() == "q" or not choice:
        sys.exit(0)

    try:
        idx = int(choice) - 1
        if idx < 0 or idx >= len(results):
            raise ValueError
    except ValueError:
        print("Invalid selection.")
        sys.exit(1)

    _, selected = results[idx]
    cwd = selected["cwd"] or "~"
    sid = selected["session_id"]

    print(f"\nResuming: cd {cwd} && claude --resume {sid}")
    resume_session(cwd, sid)


if __name__ == "__main__":
    main()
