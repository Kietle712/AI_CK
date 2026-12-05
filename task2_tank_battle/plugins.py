"""Load a built-in agent or another group's ``module:ClassName`` agent."""

from __future__ import annotations

import importlib
import importlib.util
import sys
from pathlib import Path

try:
    from .agents import BUILTIN_AGENTS
except ImportError:  # direct script execution from this task folder
    from agents import BUILTIN_AGENTS


def load_agent(spec: str, *, depth: int = 3,
               plugin_dir: str | Path | None = None) -> object:
    """Instantiate an agent by built-in name or ``module:ClassName``.

    If ``module`` ends in ``.py``, it is loaded directly from that file. A
    directory containing importable plugin modules can be supplied separately.
    External classes may accept ``depth=...`` or provide a no-argument
    constructor. See README for the required ``choose_action`` interface.
    """
    if spec in BUILTIN_AGENTS:
        return BUILTIN_AGENTS[spec](depth=depth)
    if ":" not in spec:
        raise ValueError(f"unknown agent {spec!r}; expected a built-in name or module:Class")
    module_name, class_name = spec.split(":", 1)
    if plugin_dir is not None:
        directory = str(Path(plugin_dir).resolve())
        if directory not in sys.path:
            sys.path.insert(0, directory)
    if module_name.endswith(".py") or Path(module_name).is_file():
        module_path = Path(module_name)
        if not module_path.is_absolute() and plugin_dir is not None:
            module_path = Path(plugin_dir) / module_path
        module_path = module_path.resolve()
        unique_name = f"student_agent_{module_path.stem}"
        module_spec = importlib.util.spec_from_file_location(unique_name, module_path)
        if module_spec is None or module_spec.loader is None:
            raise ImportError(f"cannot import plugin file {module_path}")
        module = importlib.util.module_from_spec(module_spec)
        sys.modules[unique_name] = module
        module_spec.loader.exec_module(module)
    else:
        module = importlib.import_module(module_name)
    agent_class = getattr(module, class_name)
    try:
        return agent_class(depth=depth)
    except TypeError:
        return agent_class()

