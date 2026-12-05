import argparse
import sys
from abc import ABC, abstractmethod
from collections.abc import Iterator, Mapping
from time import perf_counter
from types import MappingProxyType
from typing import ClassVar

import numpy as np
import numpy.typing as npt

from search_graph import draw

CharArray = npt.NDArray[np.str_]

class PuzzleSolver(ABC):
    """
    Abstract class for the chess puzzles.
    """

    # valid chars for board FEN-like, caps only even if pieces are white, empty cell is "_"
    _VALID_CHARS: ClassVar[frozenset[str]] = frozenset("KQRBN_/")

    # unicodes for chess pieces
    _UNICODES: ClassVar[Mapping[str, str]] = MappingProxyType({"K":"\u265A",
                                                               "Q":"\u265B",
                                                               "R":"\u265C",
                                                               "B":"\u265D",
                                                               "N":"\u265E",
                                                               "_":" ",
                                                               })

    # colors for king (red) and goal (bg green)
    _RED: ClassVar[str] = "\033[31m"
    _GREEN_BG: ClassVar[str] = "\033[42m"
    _RESET: ClassVar[str] = "\033[0m"

    def __init__(self, board_string: str, goal: str) -> None:
        """
        arguments:
        board_string: represents starting board using FEN-like
        goal: cell in algebraic notation
        used variables:
        graph: represents all moves in a dict of board_string [final position] => (board_string [initial position], move [in full algebraic notation])
        each board has 2 representations:
            - board_string: str, FEN-like
            - board_array: np.array of chars (only "K", "Q", "R", "B", "N", "_")
        """

        board_string = board_string.upper().strip()
        self.goal = self._validate(board_string, goal.strip())  # in numpy space
        rows = board_string.split("/")
        self.n_rows, self.n_cols = len(rows), len(rows[0])
        self.max_steps = max(self.n_rows, self.n_cols) - 1
        self.graph = {board_string: ("", "")}
        # used for display
        self.start_board = board_string
        self.final_board = self.start_board

    @property
    def n_positions(self) -> int:
        return len(self.graph)

    @staticmethod
    def _validate(board_string: str, goal: str) -> tuple[int, int]:
        """
        Check the inputs and return the goal in numpy space (row, col).
        Raises ValueError with a descriptive message on invalid input.
        """
        # board
        rows = board_string.split("/")
        if not board_string or any(not row for row in rows):
            raise ValueError("Empty board or empty row")
        if len({len(row) for row in rows}) != 1:
            raise ValueError(f"Unbalanced board: row lengths {[len(r) for r in rows]}")
        for c in board_string:
            if c not in PuzzleSolver._VALID_CHARS:
                raise ValueError(f"Unknown character {c!r} in board")
        if board_string.count("K") != 1:
            raise ValueError(f"Board must contain exactly one king, found {board_string.count('K')}")
        if "_" not in board_string:
            raise ValueError("Board must contain at least one empty cell")

        # goal
        goal = goal.lower()
        if len(goal) < 2 or not goal[0].isalpha() or not goal[1:].isdecimal():
            raise ValueError(f"Invalid goal {goal!r}, expected something like 'd3'")
        file = ord(goal[0]) - 97      # 'a' -> 0
        rank = int(goal[1:])          # 1-based, as written
        row, col = rank - 1, file
        if not (0 <= row < len(rows) and 0 <= col < len(rows[0])):
            raise ValueError(f"Goal {goal!r} is outside of the board (files a-{chr(len(rows[0]) + 96)}, ranks 1-{len(rows)})")
        return row, col

    def to_display(self, board_string: str) -> str:
        """Display string for a FEN-like board, bottom row last, king in red and goal in bg green"""
        # labels of files
        lines = ["".join(f"  {chr(97 + i)}" for i in range(self.n_cols))]
        for r, row in enumerate(board_string.split("/")):
            cells = [str(r + 1)]  # number of rank
            for c, piece in enumerate(row):
                style = ""
                if piece == "K":
                    style += self._RED
                if (r, c) == self.goal:
                    style += self._GREEN_BG
                char = f" {self._UNICODES[piece]} "
                cells.append(f"{style}{char}{self._RESET}" if style else char)
            lines.append("".join(cells))
        return "\n".join(reversed(lines))

    def board_string_to_board_array(self, board_string: str) -> CharArray:
        """Create an array from the FEN-like description of the board"""
        return np.array([list(row) for row in board_string.split("/")])

    def board_array_to_board_string(self, board_array: CharArray) -> str:
        """Create a FEN-like description of the board from an array"""
        return "/".join(["".join(row) for row in board_array])

    def get_solution(self, board_string: str) -> list[str]:
        """
        Get all moves from the starting position to the current one
        """
        moves = []
        board_string, move = self.graph[board_string]

        while move:
            moves.append(move)
            board_string, move = self.graph[board_string]

        moves.reverse()

        return moves

    def perform_move(self, board_array: CharArray, piece: str, from_row: int, from_col: int, to_row: int, to_col: int) -> CharArray:
        """
        Create a new board array from an existing one where a piece is moved from from_row, from_col to to_row, to_col
        """
        new_board_array = np.array(board_array)
        new_board_array[from_row, from_col] = "_"
        new_board_array[to_row, to_col] = piece
        return new_board_array

    @abstractmethod
    def solve(self) -> list[str] | None:
        """Return a shortest list of moves, [] if already solved, None if unsolvable"""

    def moves_to_str(self, moves: list[str] | None) -> str:
        return " ".join([f"{i}. {move}" for i, move in enumerate(moves, 1)]) if moves else "already on the goal"


    def run(self) -> list[str] | None:
        print("Starting position:")
        print(self.to_display(self.start_board))
        start = perf_counter()
        moves = self.solve()
        stop = perf_counter()
        duration = stop - start
        if moves is not None:
            if len(moves) != 0:
                print("Ending position:")
                print(self.to_display(self.final_board))
            print(f"Solution in {len(moves)} move{'s' if len(moves) != 1 else ''} (found in {duration:.2f} seconds):")
            print(self.moves_to_str(moves))
        else:
            print("No solution!")
        rate = f" ({round(self.n_positions / duration / 1000)}K pos./sec.)" if duration > 0 else ""
        print(f"Evaluated positions: {self.n_positions:,}{rate}")
        return moves

    @staticmethod
    def an(row: int, col: int) -> str:
        """algebraic notation"""
        return f"{chr(97+col)}{row+1}"

class PieceSolver(PuzzleSolver):
    """
    Represents the puzzle and solves it using a breadth-first search.
    This solver checks for all legal moves for each piece on the board.
    """

    # theoretical steps for each piece
    # - list of possible steps
    # - bool if the piece can slide
    _STEPS: ClassVar[Mapping[str, tuple[list[tuple[int, int]], bool]]] = MappingProxyType({"K":([(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)], False),
                                                                                           "Q":([(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)], True),
                                                                                           "R":([(-1, 0), (0, -1), (0, 1), (1, 0)], True),
                                                                                           "B":([(-1, -1), (-1, 1), (1, -1), (1, 1)], True),
                                                                                           "N":([(1, 2), (1, -2), (2, 1), (2, -1), (-1, 2), (-1, -2), (-2, 1), (-2, -1)], False),
                                                                                           })

    def __init__(self, board_string: str, goal: str) -> None:
        super().__init__(board_string, goal)
        self.multi_step_possible = board_string.count("_") > 1  # if a single empty cell, multi step is not possible

    def possible_moves(self, board_array: CharArray, piece: str, from_row: int, from_col: int) -> Iterator[tuple[int, int]]:
        """
        Iterator on all possible moves in the board for a given piece at position from_row, from_col
        yield: to_row, to_col
        """
        theoretical_steps, can_slide = self._STEPS[piece]

        # for pieces that can slide (Q, R, B), we handle multi step
        # if there is a single empty cell in the board, multi step is not possible
        if self.multi_step_possible and can_slide:

            for step_row, step_col in theoretical_steps:
                to_row, to_col = from_row, from_col
                for _ in range(self.max_steps):
                    to_row, to_col = to_row + step_row, to_col + step_col
                    # check we stay in the board and destination cell is empty
                    if (0 <= to_row < self.n_rows) and (0 <= to_col < self.n_cols) and (board_array[to_row, to_col] == "_"):
                        yield to_row, to_col
                    else:
                        break

        # for pieces that can't slide (K, N), we check a single step
        # if there is a single empty cell in the board, we check a single step for all pieces
        else:

            for step_row, step_col in theoretical_steps:
                to_row, to_col = from_row + step_row, from_col + step_col
                # check we stay in the board and destination cell is empty
                if (0 <= to_row < self.n_rows) and (0 <= to_col < self.n_cols) and (board_array[to_row, to_col] == "_"):
                    yield to_row, to_col

    def legal_moves(self, board_array: CharArray) -> Iterator[tuple[str, int, int, int, int]]:
        """
        Iterator on all possible moves in the board
        yield: piece, from_row, from_col, to_row, to_col
        """
        for (from_row, from_col), piece in np.ndenumerate(board_array):
            if piece == "_":
                continue
            for to_row, to_col in self.possible_moves(board_array, piece, from_row, from_col):
                yield piece, from_row, from_col, to_row, to_col

    def solve(self) -> list[str] | None:
        """
        Solves the puzzle using a breadth-first search, can be called repeatedly.
        """

        # current_boards is the list of board positions to explore
        # initialized with the starting position
        self.graph = {self.start_board: ("", "")}
        current_boards = [(self.start_board, self.board_string_to_board_array(self.start_board))]
        self.final_board = self.start_board

        # in case King is already on goal cell
        if current_boards[0][1][self.goal] == "K":
            return self.get_solution(self.start_board)

        # current positions to explore
        while current_boards:

            # next positions to explore
            # priority_boards: boards where goal is empty
            # normal_boards: other boards
            priority_boards, normal_boards = [], []

            # loop on positions to explore
            for board_string, board_array in current_boards:

                # loop on legal moves
                for piece, from_row, from_col, to_row, to_col in self.legal_moves(board_array):

                    new_board_array = self.perform_move(board_array, piece, from_row, from_col, to_row, to_col)
                    new_board_string = self.board_array_to_board_string(new_board_array)

                    # check whether position has not already been visited
                    if new_board_string in self.graph:
                        continue

                    # add position to graph
                    self.graph[new_board_string] = (board_string, f"{piece}{self.an(from_row, from_col)}-{self.an(to_row, to_col)}")

                    # check if puzzle is solved
                    if (piece == "K") and ((to_row, to_col) == self.goal):
                        self.final_board = new_board_string
                        return self.get_solution(new_board_string)

                    # add position to future explorations
                    next_boards = priority_boards if (from_row, from_col) == self.goal else normal_boards
                    next_boards.append((new_board_string, new_board_array))

            current_boards = priority_boards + normal_boards

        return None

class HoleSolver(PuzzleSolver):
    """
    Represents the puzzle and solves it using a breadth-first search.
    The board is supposed to have a single empty cell.
    This solver checks for all legal moves to reach the single hole.
    """

    # theoretical steps along with pieces
    _STEPS: ClassVar[tuple[tuple[tuple[int, int], str], ...]] = (((-1, -1), "BQK"),
                                                                ((-1, 1), "BQK"),
                                                                ((1, -1), "BQK"),
                                                                ((1, 1) ,"BQK"),
                                                                ((-1, 0), "RQK"),
                                                                ((0, 1), "RQK"),
                                                                ((1, 0), "RQK"),
                                                                ((0, -1), "RQK"),
                                                                ((1, 2), "N"),
                                                                ((1, -2), "N"),
                                                                ((2, 1), "N"),
                                                                ((2, -1), "N"),
                                                                ((-1, 2), "N"),
                                                                ((-1, -2), "N"),
                                                                ((-2, 1), "N"),
                                                                ((-2, -1), "N"))

    def __init__(self, board_string: str, goal: str) -> None:
        super().__init__(board_string, goal)
        if self.start_board.count("_") != 1:
            raise ValueError("HoleSolver requires exactly one empty cell")

    def find_hole(self, board_array: CharArray) -> tuple[int, int]:
        """Get row, col of the single empty cell"""
        for (row, col), piece in np.ndenumerate(board_array):
            if piece == "_":
                return row, col

        raise ValueError("No hole in the board")

    def legal_moves(self, board_array: CharArray, hole: tuple[int, int]) -> Iterator[tuple[str, int, int]]:
        """
        Iterator on all possible moves in the board
        yield: piece, from_row, from_col
        """
        to_row, to_col = hole

        for (row_step, col_step), pieces in self._STEPS:
            from_row, from_col = to_row - row_step, to_col - col_step
            if (0 <= from_row < self.n_rows) and (0 <= from_col < self.n_cols) and board_array[from_row, from_col] in pieces:
                yield board_array[from_row, from_col], from_row, from_col

    def solve(self) -> list[str] | None:
        """
        Solves the puzzle using a breadth-first search, can be called repeatedly.
        """

        # current_boards is the list of board positions to explore
        # initialized with the starting position
        self.graph = {self.start_board: ("", "")}
        board_array = self.board_string_to_board_array(self.start_board)
        current_boards = [(self.start_board, board_array, self.find_hole(board_array))]
        self.final_board = self.start_board

        # in case King is already on goal cell
        if current_boards[0][1][self.goal] == "K":
            return self.get_solution(self.start_board)

        # current positions to explore
        while current_boards:

            # next positions to explore
            # priority_boards: boards where goal is empty
            # normal_boards: other boards
            priority_boards, normal_boards = [], []

            # loop on positions to explore
            for board_string, board_array, hole in current_boards:

                # loop on legal moves
                for piece, from_row, from_col in self.legal_moves(board_array, hole):

                    new_board_array = self.perform_move(board_array, piece, from_row, from_col, *hole)
                    new_board_string = self.board_array_to_board_string(new_board_array)

                    # check whether position has not already been visited
                    if new_board_string in self.graph:
                        continue

                    # add position to graph
                    self.graph[new_board_string] = (board_string, f"{piece}{self.an(from_row, from_col)}-{self.an(*hole)}")

                    # check if puzzle is solved
                    if (piece == "K") and (hole == self.goal):
                        self.final_board = new_board_string
                        return self.get_solution(new_board_string)

                    # add position to future explorations
                    next_boards = priority_boards if (from_row, from_col) == self.goal else normal_boards
                    next_boards.append((new_board_string, new_board_array, (from_row, from_col)))

            current_boards = priority_boards + normal_boards

        return None

def make_solver(board_string: str, goal: str, force_piece_solver: bool = False) -> PuzzleSolver:
    """Utility function to create an appropriate solver instance"""

    use_hole_solver = board_string.count("_") == 1 and not force_piece_solver
    cls = HoleSolver if use_hole_solver else PieceSolver

    return cls(board_string, goal)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Solver for Échapper")
    parser.add_argument("board", help='board as FEN-like string, e.g. "KBQN/_NBN/RBRB"')
    parser.add_argument("goal", help="goal cell in algebraic notation, e.g. d3")
    parser.add_argument("--piece-solver", action="store_true",
                        help="force the general piece-by-piece solver")
    parser.add_argument("--draw-file", help="draw the search graph into an SVG file")
    parser.add_argument("--draw-prog", choices=["dot", "twopi", "sfdp"], default="dot", help="Graphviz layout program")
    args = parser.parse_args()

    try:
        solver = make_solver(args.board, args.goal, args.piece_solver)
    except ValueError as err:
        sys.exit(f"Error: {err}")

    solver.run()
    if args.draw_file:
        draw(solver.graph, final=solver.final_board, path=args.draw_file, prog=args.draw_prog)
