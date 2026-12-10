# Klondike Solitaire 

A complete desktop implementation of **Klondike Solitaire** written in Python with **PyQt5**. The project was designed so that every core game component maps directly onto a classic data structure that is implemented **from scratch** (no `collections.deque`, no built-in stack/queue helpers).

## Table of Contents

- [Features](#features)
- [Data Structures Used](#data-structures-used)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [How to Play](#how-to-play)
- [Controls](#controls)
- [Scoring](#scoring)
- [Architecture](#architecture)
- [Algorithms](#algorithms)
- [Complexity Notes and Known Limitations](#complexity-notes-and-known-limitations)
- [Possible Improvements](#possible-improvements)
- [Author](#author)
- [License](#license)

---

## Features

- Full Klondike rules: seven tableau columns, four suit foundations, stock and waste
- **Draw 1** and **Draw 3** modes
- **Unlimited undo / redo**, including card flips, draws, recycles and score changes
- **Hint system** that finds a legal move and highlights it on the board
- **Double-click auto-move** to send a card straight to its foundation
- Move validation with human-readable error messages (e.g. *"Only a King can go on an empty column."*)
- Live score, move counter and timer
- Click-to-select, click-to-place interaction with multi-card sequence moves
- Win detection with an end-of-game summary overlay
- Custom-painted board (`QPainter`): responsive card sizing, dynamic column compression for long stacks, selection / hint / error highlights
- Confirmation dialogs before destructive actions (new game, draw-mode change)

---

## Data Structures Used

| Game component | Data structure | Implementation | Why this structure |
|---|---|---|---|
| Foundations (×4) | **Stack** | `structures.Stack` | Cards are only added to or removed from the top; the stack size doubles as the "next rank needed" |
| Waste pile | **Stack** | `structures.Stack` | Only the most recently drawn card is playable (LIFO) |
| Stock pile | **Queue** | `structures.Queue` | Cards are drawn from the front and recycled to the back (FIFO), preserving order across recycles |
| Tableau columns (×7) | **Singly linked list** | `structures.LinkedList` | Columns grow and shrink at the tail, and a whole run of cards can be detached in one operation (`split_from`) |
| Undo history | **Stack** of `Move` objects | `structures.Stack` | Most recent action is reversed first |
| Redo history | **Stack** of `Move` objects | `structures.Stack` | Cleared whenever a new move is made |
| Card lookup | **Hash map** (`dict`) | `Game.locations` | O(1) lookup of which pile a card is in, used as an integrity check before every move |
| Shuffling | **Fisher–Yates** | `card.shuffle_deck` | Unbiased in-place shuffle in O(n) |

---

## Project Structure

```
solitaire-dsa/
├── main.py          # Entry point: creates QApplication and shows the window
├── ui.py            # PyQt5 view layer: BoardWidget (painting + input) and MainWindow (sidebar, ticker, shortcuts)
├── game.py          # Game engine: rules, validation, moves, undo/redo, scoring, hints
├── card.py          # Card class, suit/rank constants, deck creation, Fisher–Yates shuffle
├── structures.py    # Hand-written Stack, Queue, Node and LinkedList
├── requirements.txt
├── LICENSE
└── README.md
```

---

## Getting Started

### Prerequisites

- Python **3.8** or newer
- `pip`

### Installation

```bash
# 1. Clone the repository
git clone https://github.com/<your-username>/solitaire-dsa.git
cd solitaire-dsa

# 2. (Recommended) create a virtual environment
python -m venv venv
# Windows
venv\Scripts\activate
# macOS / Linux
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the game
python main.py
```

---

## How to Play

The goal is to move all 52 cards onto the four **foundations**, building each suit from Ace to King.

- **Tableau:** build down in alternating colours (red on black, black on red). Any face-up sequence can be moved as a unit. Only a King may be placed on an empty column.
- **Foundations:** one per suit, Ace first, strictly ascending, one card at a time.
- **Stock / waste:** click the stock to draw (1 or 3 cards depending on mode). When the stock is empty, click it again to recycle the waste back into the stock.
- Face-down cards in a column are turned up automatically when they become the top card.

---

## Controls

| Action | Input |
|---|---|
| Pick up a card (or a run of cards) | Click it |
| Place the selected card(s) | Click the destination pile |
| Cancel a selection | Click the same pile again or empty space |
| Draw from stock | Click the stock, or press `Space` |
| Send a card to its foundation | Double-click it |
| New game | `Ctrl+N` |
| Undo | `Ctrl+Z` |
| Redo | `Ctrl+Y` |
| Hint | `Ctrl+H` |
| Switch Draw 1 / Draw 3 | Sidebar toggle |

---

## Scoring

| Event | Points |
|---|---|
| Any card to a foundation | +10 |
| Waste to tableau | +5 |
| Turning a face-down card up | +5 |
| Foundation back to tableau | −15 |
| Recycling the waste into the stock | −10 |

The score never drops below zero. Each `Move` stores the score it actually applied, so undo restores the score exactly, even when the zero floor was hit.

---

## Architecture

The code is separated into three layers with one-way dependencies:

```
main.py ──► ui.py ──► game.py ──► card.py
                          └─────► structures.py
```

- **Model (`card.py`, `structures.py`)** – plain data and containers with no GUI imports.
- **Controller / engine (`game.py`)** – owns all rules. The UI never mutates piles directly; it calls `try_move`, `draw`, `undo`, `redo`, `auto_to_foundation` and `find_hint`, each of which returns `(success, message)`.
- **View (`ui.py`)** – paints the state and translates mouse/keyboard input into engine calls. Communication from the board to the window uses Qt signals (`message`, `changed`, `new_requested`).

### Command-style undo / redo

Every state change is captured in a `Move` object (`kind`, `source`, `dest`, `cards`, `index`, `flipped`, `applied_score`). `_apply()` performs a move and `_reverse()` undoes it exactly. Undo pops from the undo stack and pushes onto the redo stack; a fresh move clears the redo stack.

---

## Algorithms

- **Fisher–Yates shuffle** – iterates from the last index down, swapping each element with a random earlier-or-equal index.
- **Move validation (`can_place`)** – foundation: same suit and rank equal to pile size + 1; tableau: opposite colour and rank exactly one lower, or a King on an empty column.
- **Hint search (`find_hint`)** – collects every movable source (waste top and all face-up tableau cards), tries each against all foundations and columns, and returns the first legal move. Moving a King that is already at the bottom of a column is skipped to avoid pointless suggestions.
- **Adaptive column layout (`rects_for`)** – face-down cards use a small vertical offset and face-up cards a larger one; if a column would overflow the window, offsets are scaled down (minimum 30 %).
- **Hit testing** – piles are scanned and cards are checked top-to-bottom so overlapping cards resolve to the visible one.

---

## Complexity Notes and Known Limitations

This project prioritises **clarity of the underlying data structures** over raw performance. Deliberate trade-offs:

| Operation | Cost | Reason |
|---|---|---|
| `Queue.dequeue()` | O(n) | Backed by `list.pop(0)`; a head pointer or linked nodes would give O(1) |
| `LinkedList.append()` / `peek()` | O(n) | Singly linked list with no tail pointer |
| `LinkedList.split_from(i)` | O(n) | Must walk to index `i` |
| `Stack.push()` / `pop()` / `peek()` | O(1) | Array-backed |
| `Game._update_locations()` | O(52) | Rebuilt after every move; constant for a fixed deck |

With only 52 cards these costs are negligible in practice. The project currently has no automated tests, and the stock can be recycled an unlimited number of times.

---

## Possible Improvements

- Add a tail pointer to `LinkedList` and a head index (or linked nodes) to `Queue` for O(1) operations
- Drag-and-drop card movement and card animations
- Unit tests for `Game` (validation, undo/redo symmetry, score floor)
- Persistent statistics and best scores
- Vegas scoring and limited stock recycles
- Winnable-deal guarantee via a solver

---

## Author

**Umair Azhar** — Computer Science, University of Engineering & Technology (UET), Lahore

## License

Released under the [MIT License](LICENSE).
