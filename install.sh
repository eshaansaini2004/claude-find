#!/bin/bash
set -e

python3 -m venv ~/Downloads/claude-find/.venv
~/Downloads/claude-find/.venv/bin/pip install -r ~/Downloads/claude-find/requirements.txt

cat > /usr/local/bin/claude-find << 'EOF'
#!/bin/bash
source ~/Downloads/claude-find/.venv/bin/activate
python ~/Downloads/claude-find/claude_find.py "$@"
EOF

chmod +x /usr/local/bin/claude-find

echo "Done! Run: claude-find \"your query\""
