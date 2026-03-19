"""
5-row pixel font for GitHub contribution graph art.

The GitHub graph is 52 cols (weeks) × 7 rows (Sun–Sat).
Text is drawn in rows 1–5 (Mon–Fri), leaving row 0 (Sun) and row 6 (Sat) empty.

"NIKO IS HERE ❤️" is designed to fit exactly 52 columns.
"""

# Each letter: list of 5 rows (top → bottom), each row a list of 0/1.
LETTERS: dict[str, list[list[int]]] = {
    "N": [
        [1, 0, 0, 1],
        [1, 1, 0, 1],
        [1, 0, 1, 1],
        [1, 0, 0, 1],
        [1, 0, 0, 1],
    ],
    "I": [
        [1],
        [1],
        [1],
        [1],
        [1],
    ],
    "K": [
        [1, 0, 0, 1],
        [1, 0, 1, 0],
        [1, 1, 0, 0],
        [1, 0, 1, 0],
        [1, 0, 0, 1],
    ],
    "O": [
        [0, 1, 1, 0],
        [1, 0, 0, 1],
        [1, 0, 0, 1],
        [1, 0, 0, 1],
        [0, 1, 1, 0],
    ],
    "S": [
        [0, 1, 1, 1],
        [1, 0, 0, 0],
        [0, 1, 1, 0],
        [0, 0, 0, 1],
        [1, 1, 1, 0],
    ],
    "H": [
        [1, 0, 0, 1],
        [1, 0, 0, 1],
        [1, 1, 1, 1],
        [1, 0, 0, 1],
        [1, 0, 0, 1],
    ],
    "E": [
        [1, 1, 1, 1],
        [1, 0, 0, 0],
        [1, 1, 1, 0],
        [1, 0, 0, 0],
        [1, 1, 1, 1],
    ],
    "R": [
        [1, 1, 1, 0],
        [1, 0, 0, 1],
        [1, 1, 1, 0],
        [1, 0, 1, 0],
        [1, 0, 0, 1],
    ],
    # Word gap — 2 blank columns (already contains the inter-letter gap)
    " ": [
        [0, 0],
        [0, 0],
        [0, 0],
        [0, 0],
        [0, 0],
    ],
    # Heart — 5 wide
    "\u2764": [
        [0, 1, 0, 1, 0],
        [1, 1, 1, 1, 1],
        [1, 1, 1, 1, 1],
        [0, 1, 1, 1, 0],
        [0, 0, 1, 0, 0],
    ],
}


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------

def text_to_grid(text: str) -> list[list[int]]:
    """
    Convert a string into a 5-row pixel grid (list of 5 rows of 0/1 ints).

    Inter-letter gap: 1 blank column is added after each non-space letter,
    except when the next character is a space or the end of the string.

    "NIKO IS HERE ❤️" renders to exactly 52 columns.
    """
    rows: list[list[int]] = [[] for _ in range(5)]

    # Strip unicode variation selectors (e.g. U+FE0F after ❤)
    clean: list[str] = []
    for ch in text:
        if ch == "\ufe0f":
            continue
        clean.append(ch)

    for i, ch in enumerate(clean):
        letter = LETTERS.get(ch.upper(), LETTERS.get(ch))
        if letter is None:
            continue  # unknown character — skip silently

        for r in range(5):
            rows[r].extend(letter[r])

        # Add a 2-column gap after non-space letters, unless:
        #   - this is the last character, or
        #   - the next character is a space (which provides its own separation)
        if (
            ch != " "
            and i < len(clean) - 1
            and clean[i + 1] != " "
        ):
            for r in range(5):
                rows[r].extend([0, 0])

    return rows


def active_cells(text: str) -> set[tuple[int, int]]:
    """
    Return {(text_row, col)} for every lit pixel in the rendered text.
    text_row is 0–4 (maps to Monday–Friday in the contribution graph).
    """
    grid = text_to_grid(text)
    cells: set[tuple[int, int]] = set()
    for r, row in enumerate(grid):
        for c, pixel in enumerate(row):
            if pixel:
                cells.add((r, c))
    return cells


def grid_width(text: str) -> int:
    """Return the total column width of the rendered text."""
    grid = text_to_grid(text)
    return len(grid[0]) if grid and grid[0] else 0


def preview(text: str) -> str:
    """Return a string visualising the pixel grid (for terminal preview)."""
    grid = text_to_grid(text)
    lines = []
    for row in grid:
        lines.append("".join("██" if p else "  " for p in row))
    return "\n".join(lines)
