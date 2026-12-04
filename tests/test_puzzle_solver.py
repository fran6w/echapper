import csv
from pathlib import Path

import pytest

from puzzle_solver import make_solver

force_piece_solver = False

def load_daily_puzzles():
    path = Path(__file__).parent / "daily_puzzles.csv"
    with path.open(newline="") as f:
        dayly_puzzles = [pytest.param(row["board"], row["goal"], int(row["minimum"]), id=row["date"])
                         for row in csv.DictReader(f)]
    assert len(dayly_puzzles) > 0
    return dayly_puzzles

puzzle_tests = [
    pytest.param("_/K", "a2", 0, id="king-on-goal"),
    pytest.param("_BB/__K/___", "c3", 1, id="tutorial-1"),
    pytest.param("_BB/__K/__N", "c3", 2, id="tutorial-2"),
    pytest.param("_BB/_BK/_NN", "c3", 2, id="tutorial-3"),
    pytest.param("NKN/___/__B", "c3", 3, id="tutorial-4"),
    pytest.param("_BK/_NR/___", "c3", 4, id="tutorial-5"),
    pytest.param("KB_/BNB/___", "c3", 6, id="tutorial-6"),
]

puzzle_tests += load_daily_puzzles()

unsolvable_puzzle_tests = [
    pytest.param("K_/_N", "b2", 3, id="knight-blocks-goal-2x2"),
    pytest.param("KBQ/B_B/_BN", "c3", 12, id="knight-blocks-goal-3x3"),
    pytest.param("BK/_B", "b2", 2, id="bishop-blocks-goal-2x2"),
    pytest.param("KN_/_N_", "c2", 2, id="knights-wall-3x2"),
    pytest.param("KB_/BRB/_B_", "c3", 1, id="no-legal-move-3x3"),
    pytest.param("KBB/B_B/BBB", "c3", 5, id="bishop-blocks-king-3x3"),
]

@pytest.mark.parametrize("board_string, goal, expected_length", puzzle_tests)
def test_minimum_moves(board_string, goal, expected_length):
    print(f'python puzzle_solver.py "{board_string}" {goal}')
    solver = make_solver(board_string, goal, force_piece_solver)
    moves = solver.solve()
    assert moves is not None
    assert len(moves) == expected_length
    print(f"number of moves: {len(moves)} - evaluated positions: {solver.n_positions}")

@pytest.mark.parametrize("board_string, goal, expected_positions", unsolvable_puzzle_tests)
def test_no_solution(board_string, goal, expected_positions):
    print(f'python puzzle_solver.py "{board_string}" {goal}')
    solver = make_solver(board_string, goal)
    moves = solver.solve()
    assert moves is None, f"unexpected solution: {' '.join(moves)}"
    assert solver.n_positions == expected_positions
