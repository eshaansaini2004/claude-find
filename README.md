# claude-find

Search your past Claude Code sessions by describing what the conversation was about, then resume it in a new terminal window.

Claude Code's built-in `--resume` shows sessions as UUIDs with no context. This tool lets you say "find the session where I was building the auth system" and get straight to it.

## How it works

Scans all session history in `~/.claude/projects/`, fuzzy-matches your query against the first few messages of each conversation, and opens the right one in a new terminal via `claude --resume`.

## Install

```bash
git clone https://github.com/eshaansaini2004/claude-find.git ~/Downloads/claude-find
sudo bash ~/Downloads/claude-find/install.sh
```

This creates a venv, installs dependencies, and symlinks `claude-find` to `/usr/local/bin`.

If you don't want to use sudo, you can run it directly:

```bash
~/Downloads/claude-find/.venv/bin/python ~/Downloads/claude-find/claude_find.py "your query"
```

## Usage

```bash
claude-find "allergen bot"
claude-find "HEB scraper"
claude-find "auth refactor"
```

Pick a number from the results and it opens a new Terminal (or iTerm2) window with that session resumed.

## Integrate as a Claude Code skill

If you want Claude itself to find and resume sessions for you — just describe the conversation and have Claude do the rest — add this as a skill.

**1. Find your skill-creator plugin path:**

```bash
ls ~/.claude/plugins/cache/claude-plugins-official/skill-creator/
```

You'll see a hash directory like `61c0597779bd`. Use that in the path below.

**2. Create the skill:**

```bash
mkdir -p ~/.claude/plugins/cache/claude-plugins-official/skill-creator/<hash>/skills/find-session
```

**3. Add `SKILL.md`:**

```bash
cat > ~/.claude/plugins/cache/claude-plugins-official/skill-creator/<hash>/skills/find-session/SKILL.md << 'EOF'
---
name: find-session
description: >
  Find and resume a past Claude Code conversation by describing what it was about.
  ALWAYS use this skill when the user says things like "find my session about X",
  "resume my conversation about X", "find that convo where I was doing X",
  "where was I working on X", "can you find the session where we built X",
  "I want to go back to that conversation about X", or any variation of wanting
  to locate or resume a previous Claude Code chat session by describing its topic or content.
---

# find-session

Search past Claude Code sessions by topic and resume the right one in a new terminal window.

## How it works

The tool at `~/Downloads/claude-find/claude_find.py` indexes all session history from `~/.claude/projects/` and fuzzy-matches against session content.

## Steps

1. **Extract the search query** from what the user said. Pull out the topic/subject they're describing (e.g. "allergen bot", "HEB scraper", "auth refactor").

2. **Run the search:**
   ```bash
   cd ~/Downloads/claude-find && .venv/bin/python claude_find.py "<query>"
   ```
   This prints numbered results with score, date, directory, slug, and a preview of the first user message.

3. **Show the results** to the user. Ask which one they want — just the number.

4. **Parse the selected session** from the output: grab the `session:` UUID and the directory path on that result's block.

5. **Open in a new terminal** using osascript. Check if iTerm2 is running first:
   ```bash
   osascript -e 'application "iTerm2" is running'
   ```

   If iTerm2 is running:
   ```
   osascript -e '
   tell application "iTerm2"
       create window with default profile
       tell current session of current window
           write text "cd <cwd> && claude --resume <session-id>"
       end tell
   end tell'
   ```

   If not, use Terminal.app:
   ```bash
   osascript -e '
   tell application "Terminal"
       do script "cd <cwd> && claude --resume <session-id>"
       activate
   end tell'
   ```

6. Tell the user the session is opening and what it was (slug + date + directory).

## Notes

- If the search returns no strong matches (all scores below 40), tell the user and suggest trying different keywords.
- The script is at `~/Downloads/claude-find/claude_find.py` — if it errors, the venv may need rebuilding: `cd ~/Downloads/claude-find && python3 -m venv .venv && .venv/bin/pip install thefuzz python-Levenshtein`.
EOF
```

Once the skill file is in place, restart Claude Code. From then on you can just say "find my session about X" and Claude will handle the search and resume automatically.

## Requirements

- macOS (uses osascript for terminal automation)
- Python 3.8+
- Claude Code installed (`claude` in PATH)
