"""Kakuro boards transcribed from the assignment PDF figures (pages 4-5)."""

try:
    from .kakuro import KakuroPuzzle
except ImportError:  # direct script execution from this task folder
    from kakuro import KakuroPuzzle

EXAMPLE_BOARD = """
# # D21 D14 #
# A12/D14 W W D11
A21 W W W W
A11 W W W W
# A16 W W #
"""

COMPLEX_TEST_BOARD = """
# # D44 D16 D9 # D15 D44 #
# A22 W W W A3/D11 W W D14
# A28/D17 W W W W W W W
A14 W W # A20/D12 W W W W
A17 W W D29/A22 W W W W D7
# A28/D12 W W W W A12 W W
A14 W W W W D7 A6/D12 W W
A39 W W W W W W W #
# A16 W W A8 W W W #
"""

# A small consistent board whose generalized arc consistency reaches a fixed
# point before all variables are singleton. Its first search branch fails, so
# the UI can visibly demonstrate domain restoration and backtracking.
SEARCH_DEMO_BOARD = """
# D15 D13 D11
A10 W W W
A16 W W W
A13 W W W
"""


def load_puzzles() -> dict[str, KakuroPuzzle]:
    return {
        "example": KakuroPuzzle.from_ascii(EXAMPLE_BOARD, name="Example 5x5"),
        "complex": KakuroPuzzle.from_ascii(COMPLEX_TEST_BOARD,
                                           name="Assignment complex 9x9"),
        "search-demo": KakuroPuzzle.from_ascii(SEARCH_DEMO_BOARD,
                                               name="Backtracking demo 4x4"),
    }

