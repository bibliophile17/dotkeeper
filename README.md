# 🗂 dotkeeper — Dotfile Backup & Restore Manager

A simple CLI tool to track, back up, and restore your Linux config files (dotfiles).
Never lose your shell, vim, or git settings again.

---

## Features

- **Track** any dotfile or config file
- **Back up** all tracked files with a timestamp and optional note
- **Restore** from any previous backup in one command
- **History** — see all backups with date, file count, and notes
- **Status** — quick overview of what's tracked and when you last backed up
- Auto-detects common dotfiles (`--defaults` flag)
- No external database — everything stored as plain files in `~/.dotkeeper`

---

## Installation

```bash
git clone https://github.com/yourusername/dotkeeper.git
cd dotkeeper
pip install -r requirements.txt
```

---

## Usage

### Add dotfiles to track

```bash
# Add specific files
python dotkeeper.py add ~/.bashrc ~/.vimrc ~/.gitconfig

# Add common dotfiles automatically
python dotkeeper.py add --defaults
```

### Back up all tracked files

```bash
python dotkeeper.py backup
python dotkeeper.py backup --note "before switching to zsh"
```

### List tracked files

```bash
python dotkeeper.py list
```

### View backup history

```bash
python dotkeeper.py history
```

### Restore from latest backup

```bash
python dotkeeper.py restore --latest
```

### Restore from a specific backup

```bash
python dotkeeper.py restore 20240601_143022
```

### Quick status summary

```bash
python dotkeeper.py status
```

### Stop tracking a file

```bash
python dotkeeper.py remove ~/.vimrc
```

---

## How it works

- Tracked files and backup metadata are stored in `~/.dotkeeper/registry.json`
- Each backup creates a timestamped folder under `~/.dotkeeper/backups/`
- Files are copied with `shutil.copy2` to preserve metadata
- No symlinks, no Git — plain file copies, easy to inspect

---

## Default dotfiles detected

```
~/.bashrc       ~/.bash_profile    ~/.zshrc
~/.vimrc        ~/.gitconfig       ~/.profile
~/.tmux.conf    ~/.inputrc
```

---

## Requirements

- Python 3.8+
- Works on Linux and macOS
- Libraries: `rich`, `click` (no system dependencies)

---

## Project Structure

```
dotkeeper/
├── dotkeeper.py      # Main CLI tool
├── requirements.txt  # Dependencies
└── README.md         # This file
```

---

## Why I built this

Setting up a new Linux machine means reconfiguring everything from scratch.
dotkeeper solves that by giving developers a fast, no-fuss way to back up and restore their environment — no cloud accounts, no complex tools, just files.

---
