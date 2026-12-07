"""Tests for loading external agents and running them in the PyGame loop.

Run from the source folder:  python -m unittest task2_tank_battle.test_plugins -v
The UI test uses SDL's dummy video driver, so no window is needed.
"""

from __future__ import annotations

import os
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

from .agents import HeuristicAlphaBetaAgent
from .model import Action, GameState
from .plugins import PluginError, load_agent, normalize_action, parse_spec

AGENT_SOURCE = textwrap.dedent('''
    class FireAgent:
        """No-argument constructor; answers with a lower-case string."""
        def choose_action(self, state, player):
            return "fire"

    class DepthAgent:
        def __init__(self, depth=1):
            self.depth = depth
        def choose_action(self, state, player):
            return "STAY"

    class KwargsAgent:
        def __init__(self, **options):
            self.options = options
        def choose_action(self, state, player):
            return "MOVE_UP"

    class BadAgent:
        def choose_action(self, state, player):
            return "JUMP"

    class CrashAgent:
        def choose_action(self, state, player):
            raise RuntimeError("boom")

    class NoActionAgent:
        pass
''')


class PluginLoadingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.folder = tempfile.TemporaryDirectory()
        cls.root = Path(cls.folder.name)
        (cls.root / "team_x_agent.py").write_text(AGENT_SOURCE, encoding="utf-8")
        package = cls.root / "team_y"
        package.mkdir()
        (package / "__init__.py").write_text("", encoding="utf-8")
        (package / "bots.py").write_text(AGENT_SOURCE, encoding="utf-8")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.folder.cleanup()

    def test_builtin_names(self) -> None:
        agent = load_agent("heuristic-alpha-beta", depth=2)
        self.assertIsInstance(agent, HeuristicAlphaBetaAgent)

    def test_module_with_plugin_dir(self) -> None:
        agent = load_agent("team_x_agent:FireAgent", plugin_dir=self.root)
        self.assertEqual(normalize_action(agent.choose_action(GameState.new_game(), 0)),
                         Action.FIRE)

    def test_dotted_package_module(self) -> None:
        agent = load_agent("team_y.bots:DepthAgent", depth=4, plugin_dir=self.root)
        self.assertEqual(agent.depth, 4)

    def test_relative_file_inside_plugin_dir(self) -> None:
        agent = load_agent("team_x_agent.py:DepthAgent", depth=2, plugin_dir=self.root)
        self.assertEqual(agent.depth, 2)

    def test_absolute_file_path(self) -> None:
        path = (self.root / "team_x_agent.py").resolve()
        agent = load_agent(f"{path}:KwargsAgent", depth=5)
        self.assertEqual(agent.options, {"depth": 5})

    def test_same_file_loaded_twice_reuses_module(self) -> None:
        path = (self.root / "team_x_agent.py").resolve()
        first = load_agent(f"{path}:FireAgent")
        second = load_agent(f"{path}:FireAgent")
        self.assertIs(type(first), type(second))

    def test_windows_drive_path_is_split_at_last_colon(self) -> None:
        self.assertEqual(parse_spec(r"C:\teams\x\agent.py:MyAgent"),
                         (r"C:\teams\x\agent.py", "MyAgent"))
        self.assertEqual(parse_spec("pkg.mod:Cls"), ("pkg.mod", "Cls"))
        if sys.platform != "win32":
            # Not a real file here: the loader must report the path, not
            # try to import a module called "C".
            with self.assertRaisesRegex(PluginError, "not found"):
                load_agent(r"C:\teams\x\agent.py:MyAgent")

    def test_errors_are_clear(self) -> None:
        with self.assertRaises(PluginError):
            load_agent("not-an-agent")
        with self.assertRaises(PluginError):
            load_agent("team_x_agent:Missing", plugin_dir=self.root)
        with self.assertRaises(PluginError):
            load_agent("team_x_agent:NoActionAgent", plugin_dir=self.root)
        with self.assertRaises(PluginError):
            load_agent("x:Y", plugin_dir=self.root / "missing-folder")

    def test_normalize_action(self) -> None:
        self.assertEqual(normalize_action(" move_left "), Action.MOVE_LEFT)
        self.assertEqual(normalize_action(Action.STAY), Action.STAY)
        for bad in ("JUMP", None, 3):
            with self.assertRaises(PluginError):
                normalize_action(bad)


class HeadlessUiTest(unittest.TestCase):
    """Play short games through the real PyGame loop with a dummy display."""

    @classmethod
    def setUpClass(cls) -> None:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
        os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
        cls.folder = tempfile.TemporaryDirectory()
        cls.root = Path(cls.folder.name)
        (cls.root / "team_x_agent.py").write_text(AGENT_SOURCE, encoding="utf-8")
        try:
            import pygame  # noqa: F401
        except ImportError:
            raise unittest.SkipTest("pygame is not installed")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.folder.cleanup()

    def _play(self, p1: str, p2: str, plies: int) -> GameState:
        from .game_ui import run_game
        shot = self.root / f"{p1.split(':')[-1]}_{p2.split(':')[-1]}.png"
        state = run_game(p1, p2, depth=1, plugin_dir=str(self.root),
                         move_delay_ms=0, max_plies=plies, screenshot=str(shot))
        self.assertTrue(shot.is_file())
        return state

    def test_external_agent_against_builtin(self) -> None:
        state = self._play("team_x_agent:FireAgent", "heuristic-alpha-beta", 6)
        self.assertGreaterEqual(state.round_number, 4)

    def test_external_agents_play_each_other(self) -> None:
        state = self._play("team_x_agent:FireAgent", "team_x_agent:DepthAgent", 4)
        self.assertEqual(state.round_number, 3)

    def test_illegal_or_crashing_agent_plays_stay(self) -> None:
        reference = GameState.new_game(0)
        state = self._play("team_x_agent:BadAgent", "team_x_agent:CrashAgent", 4)
        # Both agents were replaced by STAY, so the tanks never moved.
        self.assertEqual([t.position for t in state.tanks],
                         [t.position for t in reference.tanks])
        self.assertFalse(state.bullets)


if __name__ == "__main__":
    unittest.main()
