"""Smoke test for handler registration."""

from aiogram.filters import Command

from bot.routers import build_routers


def _collect_command_names(router) -> set[str]:
    commands: set[str] = set()
    stack = [router]
    while stack:
        current = stack.pop()
        for handler in current.message.handlers:
            for filter_obj in handler.filters:
                if isinstance(filter_obj.callback, Command):
                    commands.update(filter_obj.callback.commands)
        stack.extend(current.sub_routers)
    return commands


def test_start_and_help_registered() -> None:
    router = build_routers()
    commands = _collect_command_names(router)
    assert {"start", "help"}.issubset(commands)
