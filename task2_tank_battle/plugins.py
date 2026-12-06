"""Load a built-in agent or another group's agent class.

Accepted agent specifications:

* a built-in name: ``minimax``, ``alpha-beta``, ``heuristic-minimax``,
  ``heuristic-alpha-beta``;
* ``module:ClassName`` - an importable module, optionally from ``plugin_dir``
  (dotted package paths such as ``team.agents:MyAgent`` also work);
* ``path/to/file.py:ClassName`` - a Python file, relative to ``plugin_dir``
  or to the current folder, or absolute. Windows drive paths such as
  ``C:\\teams\\agent.py:MyAgent`` are supported because the class name is
  taken after the LAST colon.

The class may take ``depth=...`` or have a no-argument constructor and must
implement ``choose_action(state, player)`` returning an ``Action`` or one of
the six action names (case-insensitive).
"""

from __future__ import annotations

import hashlib
import importlib
import importlib.util
import inspect
import sys
from pathlib import Path

try:
    from .agents import BUILTIN_AGENTS
    from .model import Action
except ImportError:  # direct script execution from this task folder
    from agents import BUILTIN_AGENTS
    from model import Action


class PluginError(ValueError):
    """Raised when an external agent cannot be loaded or answers illegally."""


def parse_spec(spec: str) -> tuple[str, str]:
    """Split ``module_or_file:ClassName`` at the last colon."""
    module_name, separator, class_name = spec.strip().rpartition(":")
    if not separator or not module_name or not class_name.isidentifier():
        raise PluginError(
            f"unknown agent {spec!r}; expected one of {sorted(BUILTIN_AGENTS)}, "
            "'module:ClassName' or 'path/to/file.py:ClassName'")
    return module_name, class_name


def _looks_like_file(module_name: str) -> bool:
    return (module_name.endswith(".py") or "/" in module_name
            or "\\" in module_name or (len(module_name) > 1 and module_name[1] == ":"))


def _load_file(module_name: str, plugin_dir: str | Path | None):
    module_path = Path(module_name)
    if not module_path.is_absolute() and not module_path.is_file() and plugin_dir is not None:
        module_path = Path(plugin_dir) / module_path
    module_path = module_path.resolve()
    if not module_path.is_file():
        raise PluginError(f"plugin file not found: {module_path}")
    # Make sibling imports inside the plugin file work.
    folder = str(module_path.parent)
    if folder not in sys.path:
        sys.path.insert(0, folder)
    digest = hashlib.sha1(str(module_path).encode("utf-8")).hexdigest()[:10]
    unique_name = f"tank_plugin_{module_path.stem}_{digest}"
    if unique_name in sys.modules:
        return sys.modules[unique_name]
    module_spec = importlib.util.spec_from_file_location(unique_name, module_path)
    if module_spec is None or module_spec.loader is None:
        raise PluginError(f"cannot import plugin file {module_path}")
    module = importlib.util.module_from_spec(module_spec)
    sys.modules[unique_name] = module
    try:
        module_spec.loader.exec_module(module)
    except Exception:
        del sys.modules[unique_name]
        raise
    return module


def _instantiate(agent_class: type, depth: int) -> object:
    try:
        parameters = inspect.signature(agent_class).parameters
    except (TypeError, ValueError):
        parameters = {}
    accepts_depth = "depth" in parameters or any(
        p.kind is inspect.Parameter.VAR_KEYWORD for p in parameters.values())
    # Only the constructor call is inside this branch, so a TypeError raised by
    # the plugin's own code is not silently retried with other arguments.
    return agent_class(depth=depth) if accepts_depth else agent_class()


def load_agent(spec: str, *, depth: int = 3,
               plugin_dir: str | Path | None = None) -> object:
    """Instantiate an agent from a built-in name or an external class spec."""
    if spec in BUILTIN_AGENTS:
        return BUILTIN_AGENTS[spec](depth=depth)
    module_name, class_name = parse_spec(spec)
    if plugin_dir is not None:
        directory = str(Path(plugin_dir).resolve())
        if not Path(directory).is_dir():
            raise PluginError(f"plugin directory not found: {directory}")
        if directory not in sys.path:
            sys.path.insert(0, directory)
    if _looks_like_file(module_name):
        module = _load_file(module_name, plugin_dir)
    else:
        module = importlib.import_module(module_name)
    agent_class = getattr(module, class_name, None)
    if agent_class is None or not inspect.isclass(agent_class):
        raise PluginError(f"{module_name!r} has no class named {class_name!r}")
    agent = _instantiate(agent_class, depth)
    if not callable(getattr(agent, "choose_action", None)):
        raise PluginError(f"{class_name} must implement choose_action(state, player)")
    return agent


def normalize_action(value: object) -> Action:
    """Convert an agent's answer to an ``Action`` or raise ``PluginError``."""
    if isinstance(value, Action):
        return value
    if isinstance(value, str):
        name = value.strip().upper()
        if name in Action.__members__:
            return Action[name]
    raise PluginError(f"illegal action {value!r}; expected one of "
                      f"{[action.value for action in Action]}")
