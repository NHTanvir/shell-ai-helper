"""sai "<task>": describe what you want, get one command, confirm it, run it."""

from __future__ import annotations

import argparse
import sys

from . import __version__, confirm, context, extract, history, integrate, prompts, providers, risk
from .config import Config, ConfigError, api_key, load

EXIT_OK, EXIT_ABORT, EXIT_USAGE, EXIT_MODEL, EXIT_NOCMD = 0, 1, 2, 3, 4
STDIN_CAP = 8000


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="sai", description="Describe a shell task in plain words and get the command.")
    p.add_argument("--version", action="version", version=__version__)
    p.add_argument("task", nargs="*", help="what you want to do (or, with --explain, the command to explain)")
    p.add_argument("--print", "-p", dest="print_only", action="store_true", help="only print the command; never run it")
    p.add_argument("--explain", "-e", action="store_true", help="explain a command instead of writing one")
    p.add_argument("--profile", help="profile from config.toml")
    p.add_argument("--quiet", "-q", action="store_true", help="print nothing but the command (for the key bindings)")
    p.add_argument("--with-ls", action="store_true", help="tell the model what is in the current folder")
    p.add_argument("--small", action="store_true", help="prompt tuned for small local models")
    p.add_argument(
        "--install-integration",
        metavar="SHELL",
        choices=list(integrate.FILES),
        help="add the Ctrl+X Ctrl+A key binding to your rc file",
    )
    p.add_argument("--uninstall-integration", metavar="SHELL", choices=list(integrate.FILES))
    return p


def read_stdin() -> str:
    if sys.stdin is None or sys.stdin.isatty():
        return ""
    return sys.stdin.read(STDIN_CAP)


def ask_model(cfg: Config, key: str, task: str, ctx: str, small: bool) -> tuple[str | None, str]:
    """(command, raw reply). One retry with a stricter instruction when the first reply was not a single command."""
    system = prompts.command_system(ctx, small or cfg.profile.small)
    raw = providers.complete(cfg, key, system, task)
    cmd = extract.extract_command(raw)
    if cmd is None:
        raw = providers.complete(cfg, key, system, f"{task}\n\n{prompts.STRICT_RETRY}")
        cmd = extract.extract_command(raw)
    return cmd, raw


def main(argv: list[str] | None = None) -> int:
    a = build_parser().parse_args(argv)
    if a.install_integration or a.uninstall_integration:
        shell = a.install_integration or a.uninstall_integration
        f, changed = (integrate.install if a.install_integration else integrate.uninstall)(shell)
        print(
            f"{'updated' if changed else 'no change to'} {f}"
            + (
                ". Restart your shell, then press Ctrl+X Ctrl+A on a line describing a task."
                if changed and a.install_integration
                else ""
            )
        )
        return EXIT_OK
    task = " ".join(a.task).strip()
    piped = read_stdin()
    if not task and not piped:
        print('error: say what you want, for example: sai "list the five biggest files here"', file=sys.stderr)
        return EXIT_USAGE
    try:
        cfg = load(a.profile)
        key = api_key(cfg.profile)
        ctx = context.describe(with_ls=a.with_ls)
        if a.explain:
            target = task or piped.strip()
            for chunk in providers.stream(cfg, key, prompts.explain_system(ctx), target):
                sys.stdout.write(chunk)
                sys.stdout.flush()
            print()
            return EXIT_OK
        full = task + (f"\n\nInput given on stdin (use it as context):\n{piped}" if piped and task else "")
        cmd, raw = ask_model(cfg, key, full or piped, ctx, a.small)
    except ConfigError as error:
        print(f"error: {error}", file=sys.stderr)
        return EXIT_USAGE
    except providers.ProviderError as error:
        print(f"error: {error}", file=sys.stderr)
        return EXIT_MODEL
    if cmd is None:
        print(f"error: the model did not return a single command. Its reply was:\n{raw[:400]}", file=sys.stderr)
        return EXIT_NOCMD
    r = risk.assess(cmd)
    history.record(task or piped[:80], cmd, r.level, "print" if a.print_only else "suggest")
    interactive = sys.stdin is not None and sys.stdin.isatty() and sys.stdout.isatty()
    if a.print_only or not interactive:
        if not interactive and not a.print_only and not a.quiet:
            print("# not running it: there is no terminal to confirm in", file=sys.stderr)
        if r.level != "low" and not a.quiet:
            print(f"# {r.level.upper()} RISK: {'; '.join(r.reasons)}", file=sys.stderr)
        print(cmd)
        return EXIT_OK
    color = sys.stdout.isatty()
    while True:
        choice = confirm.ask(cmd, r, color=color)
        if choice.action == "abort":
            history.record(task, cmd, r.level, "abort")
            return EXIT_ABORT
        if choice.action == "describe":
            for chunk in providers.stream(cfg, key, prompts.explain_system(ctx), cmd):
                sys.stdout.write(chunk)
                sys.stdout.flush()
            print()
            continue
        run = r.dry_run if choice.action == "dry-run" and r.dry_run else cmd
        history.record(task, run, r.level, choice.action)
        return confirm.run_command(run)


if __name__ == "__main__":
    raise SystemExit(main())
