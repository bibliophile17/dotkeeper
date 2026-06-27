"""
dotkeeper — Dotfile Backup & Restore Manager
Track, back up, and restore your Linux config files with ease.
"""

import os
import shutil
import json
import datetime
import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box
from rich.text import Text
from rich.prompt import Confirm

console = Console()

# Config 

HOME = os.path.expanduser("~")
DOTKEEPER_DIR = os.path.join(HOME, ".dotkeeper")
BACKUP_DIR = os.path.join(DOTKEEPER_DIR, "backups")
REGISTRY_FILE = os.path.join(DOTKEEPER_DIR, "registry.json")

# Common dotfiles pre-loaded for convenience
DEFAULT_DOTFILES = [
    "~/.bashrc",
    "~/.bash_profile",
    "~/.zshrc",
    "~/.vimrc",
    "~/.gitconfig",
    "~/.profile",
    "~/.tmux.conf",
    "~/.inputrc",
]


def ensure_dirs():
    os.makedirs(BACKUP_DIR, exist_ok=True)


def load_registry():
    if not os.path.exists(REGISTRY_FILE):
        return {"tracked": [], "backups": []}
    with open(REGISTRY_FILE) as f:
        return json.load(f)


def save_registry(data):
    ensure_dirs()
    with open(REGISTRY_FILE, "w") as f:
        json.dump(data, f, indent=2)


def expand(path):
    return os.path.expanduser(path)


def short(path):
    """Replace home dir with ~ for display."""
    return path.replace(HOME, "~")


def timestamp():
    return datetime.datetime.now().strftime("%Y%m%d_%H%M%S")


# CLI 
@click.group()
def cli():
    """🗂  dotkeeper — Dotfile Backup & Restore Manager

    Track, back up, and restore your Linux config files.
    """
    ensure_dirs()


# ADD 

@cli.command()
@click.argument("paths", nargs=-1)
@click.option("--defaults", "-d", is_flag=True, help="Add common dotfiles automatically")
def add(paths, defaults):
    """Add dotfile(s) to the tracking list.

    \b
    Examples:
      python dotkeeper.py add ~/.bashrc ~/.vimrc
      python dotkeeper.py add --defaults
    """
    registry = load_registry()
    tracked = set(registry["tracked"])

    to_add = list(paths)
    if defaults:
        to_add += DEFAULT_DOTFILES

    if not to_add:
        console.print("[yellow]No files specified. Use --defaults or pass file paths.[/yellow]")
        return

    added, skipped, missing = [], [], []

    for raw in to_add:
        full = expand(raw)
        if not os.path.exists(full):
            missing.append(raw)
            continue
        if full in tracked:
            skipped.append(raw)
            continue
        tracked.add(full)
        added.append(raw)

    registry["tracked"] = list(tracked)
    save_registry(registry)

    for f in added:
        console.print(f"  [green]✔ Added[/green]   {f}")
    for f in skipped:
        console.print(f"  [dim]↩ Already tracked[/dim]  {f}")
    for f in missing:
        console.print(f"  [red]✘ Not found[/red]   {f}")

    if added:
        console.print(f"\n[bold green]{len(added)} file(s) added.[/bold green] Run [cyan]backup[/cyan] to save them.")


# LIST 
@cli.command("list")
def list_files():
    """List all tracked dotfiles and their status."""
    registry = load_registry()
    tracked = registry.get("tracked", [])

    if not tracked:
        console.print("[yellow]No dotfiles tracked yet. Run [bold]add[/bold] to get started.[/yellow]")
        return

    table = Table(box=box.ROUNDED, padding=(0, 1))
    table.add_column("File", style="cyan")
    table.add_column("Exists", justify="center", width=8)
    table.add_column("Last Modified")
    table.add_column("Size", justify="right")

    for path in sorted(tracked):
        if os.path.exists(path):
            stat = os.stat(path)
            mtime = datetime.datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M")
            size = f"{stat.st_size} B" if stat.st_size < 1024 else f"{stat.st_size/1024:.1f} KB"
            exists = "[green]✔[/green]"
        else:
            mtime = "[dim]—[/dim]"
            size = "[dim]—[/dim]"
            exists = "[red]✘[/red]"

        table.add_row(short(path), exists, mtime, size)

    console.print(Panel(table, title="[bold cyan]Tracked Dotfiles[/bold cyan]", box=box.ROUNDED))
    console.print(f"[dim]{len(tracked)} file(s) tracked.[/dim]")


# REMOVE 

@cli.command()
@click.argument("path")
def remove(path):
    """Stop tracking a dotfile (does not delete the file).

    \b
    Example:
      python dotkeeper.py remove ~/.vimrc
    """
    registry = load_registry()
    full = expand(path)
    if full in registry["tracked"]:
        registry["tracked"].remove(full)
        save_registry(registry)
        console.print(f"[yellow]✔ Removed from tracking:[/yellow] {path}")
    else:
        console.print(f"[red]Not tracked:[/red] {path}")


# BACKUP 

@cli.command()
@click.option("--note", "-n", default="", help="Optional note for this backup")
def backup(note):
    """Back up all tracked dotfiles with a timestamp.

    \b
    Examples:
      python dotkeeper.py backup
      python dotkeeper.py backup --note "before trying zsh"
    """
    registry = load_registry()
    tracked = registry.get("tracked", [])

    if not tracked:
        console.print("[yellow]Nothing to back up. Add files first with [bold]add[/bold].[/yellow]")
        return

    ts = timestamp()
    backup_path = os.path.join(BACKUP_DIR, ts)
    os.makedirs(backup_path)

    saved, failed = [], []

    for path in tracked:
        if not os.path.exists(path):
            failed.append(path)
            continue
        dest = os.path.join(backup_path, os.path.basename(path))
        # Handle duplicates (e.g. two files named .bashrc from different dirs)
        if os.path.exists(dest):
            dest = os.path.join(backup_path, path.replace("/", "_").lstrip("_"))
        shutil.copy2(path, dest)
        saved.append(path)
        console.print(f"  [green]✔ Backed up[/green]  {short(path)}")

    for path in failed:
        console.print(f"  [red]✘ Not found[/red]  {short(path)}")

    # Save backup metadata
    backup_entry = {
        "id": ts,
        "timestamp": datetime.datetime.now().isoformat(),
        "note": note,
        "files": saved,
        "path": backup_path,
    }
    registry.setdefault("backups", []).append(backup_entry)
    save_registry(registry)

    console.print(
        f"\n[bold green]Backup complete![/bold green] "
        f"[cyan]{len(saved)}[/cyan] file(s) saved"
        + (f" — [dim]{note}[/dim]" if note else "")
        + f"\n[dim]Stored at: {backup_path}[/dim]"
    )


#HISTORY 

@cli.command()
def history():
    """Show all previous backups."""
    registry = load_registry()
    backups = registry.get("backups", [])

    if not backups:
        console.print("[yellow]No backups yet. Run [bold]backup[/bold] to create one.[/yellow]")
        return

    table = Table(box=box.ROUNDED, padding=(0, 1))
    table.add_column("#", style="dim", width=4)
    table.add_column("ID / Timestamp", style="cyan")
    table.add_column("Files", justify="center", width=7)
    table.add_column("Note")
    table.add_column("Exists", justify="center", width=8)

    for i, b in enumerate(reversed(backups), 1):
        exists = "[green]✔[/green]" if os.path.exists(b["path"]) else "[red]✘[/red]"
        dt = datetime.datetime.fromisoformat(b["timestamp"]).strftime("%Y-%m-%d %H:%M:%S")
        table.add_row(
            str(i),
            dt,
            str(len(b["files"])),
            b.get("note") or "[dim]—[/dim]",
            exists,
        )

    console.print(Panel(table, title="[bold cyan]Backup History[/bold cyan]", box=box.ROUNDED))
    console.print(f"[dim]{len(backups)} backup(s) total.[/dim]")


# RESTORE 

@cli.command()
@click.argument("backup_id", required=False)
@click.option("--latest", "-l", is_flag=True, help="Restore the most recent backup")
@click.option("--yes", "-y", is_flag=True, help="Skip confirmation prompt")
def restore(backup_id, latest, yes):
    """Restore dotfiles from a backup.

    \b
    Examples:
      python dotkeeper.py restore --latest
      python dotkeeper.py restore 20240601_143022
    """
    registry = load_registry()
    backups = registry.get("backups", [])

    if not backups:
        console.print("[yellow]No backups found.[/yellow]")
        return

    # Pick backup
    if latest:
        target = backups[-1]
    elif backup_id:
        target = next((b for b in backups if b["id"] == backup_id), None)
        if not target:
            console.print(f"[red]Backup not found:[/red] {backup_id}")
            console.print("[dim]Run [bold]history[/bold] to see available backups.[/dim]")
            return
    else:
        # Show last 5 and ask
        console.print("[bold]Recent backups:[/bold]")
        recent = backups[-5:]
        for i, b in enumerate(reversed(recent), 1):
            dt = datetime.datetime.fromisoformat(b["timestamp"]).strftime("%Y-%m-%d %H:%M:%S")
            note = f"  [dim]{b['note']}[/dim]" if b.get("note") else ""
            console.print(f"  [cyan]{i}.[/cyan] {dt} — {len(b['files'])} files{note}")
        console.print("\nTip: use [cyan]--latest[/cyan] or pass a backup ID from [cyan]history[/cyan].")
        return

    if not os.path.exists(target["path"]):
        console.print(f"[red]Backup folder missing:[/red] {target['path']}")
        return

    dt = datetime.datetime.fromisoformat(target["timestamp"]).strftime("%Y-%m-%d %H:%M:%S")
    console.print(f"\n[bold]Restoring backup:[/bold] {dt}")
    if target.get("note"):
        console.print(f"[dim]Note: {target['note']}[/dim]")
    console.print(f"[dim]Files: {len(target['files'])}[/dim]\n")

    if not yes:
        if not Confirm.ask("[yellow]This will overwrite your current dotfiles. Continue?[/yellow]"):
            console.print("[dim]Cancelled.[/dim]")
            return

    restored, failed = [], []

    for original_path in target["files"]:
        filename = os.path.basename(original_path)
        src = os.path.join(target["path"], filename)
        # Handle name collision storage format
        if not os.path.exists(src):
            src = os.path.join(target["path"], original_path.replace("/", "_").lstrip("_"))
        if not os.path.exists(src):
            failed.append(original_path)
            continue
        os.makedirs(os.path.dirname(original_path), exist_ok=True)
        shutil.copy2(src, original_path)
        restored.append(original_path)
        console.print(f"  [green]✔ Restored[/green]  {short(original_path)}")

    for f in failed:
        console.print(f"  [red]✘ Source missing[/red]  {short(f)}")

    console.print(f"\n[bold green]Restore complete![/bold green] {len(restored)} file(s) restored.")


# STATUS 

@cli.command()
def status():
    """Show a quick summary of dotkeeper state."""
    registry = load_registry()
    tracked = registry.get("tracked", [])
    backups = registry.get("backups", [])

    existing = [p for p in tracked if os.path.exists(p)]
    missing = [p for p in tracked if not os.path.exists(p)]
    last_backup = backups[-1] if backups else None

    table = Table(box=None, padding=(0, 1), show_header=False)
    table.add_column(width=22, style="dim")
    table.add_column()

    table.add_row("Tracked files", f"[cyan]{len(tracked)}[/cyan]")
    table.add_row("Files found", f"[green]{len(existing)}[/green]")
    if missing:
        table.add_row("Files missing", f"[red]{len(missing)}[/red]")
    table.add_row("Total backups", f"[cyan]{len(backups)}[/cyan]")

    if last_backup:
        dt = datetime.datetime.fromisoformat(last_backup["timestamp"]).strftime("%Y-%m-%d %H:%M:%S")
        table.add_row("Last backup", f"[green]{dt}[/green]")
        if last_backup.get("note"):
            table.add_row("Last note", f"[dim]{last_backup['note']}[/dim]")
    else:
        table.add_row("Last backup", "[yellow]Never[/yellow]")

    table.add_row("Storage location", f"[dim]{DOTKEEPER_DIR}[/dim]")

    console.print(Panel(table, title="[bold cyan]dotkeeper status[/bold cyan]", box=box.ROUNDED))

    if missing:
        console.print("[dim]Missing files (tracked but not on disk):[/dim]")
        for f in missing:
            console.print(f"  [red]✘[/red] {short(f)}")


if __name__ == "__main__":
    cli()
