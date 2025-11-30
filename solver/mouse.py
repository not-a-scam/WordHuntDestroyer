"""Mouse playback utilities for playing board answers as mouse movements.

Functions here translate board cell paths (list of (row,col) tuples) into
screen pixel coordinates using `board.get_cell(r, c).get_coord()` and then
perform mouse movements.

This module prefers `pyautogui` for cross-platform mouse control. If
`pyautogui` is not installed the functions will fall back to a dry-run that
prints coordinates instead of moving the pointer.
"""
from typing import Iterable, List, Tuple, Dict, Optional
from pynput.mouse import Controller as _PynputController, Button as _PynputButton
import time
import threading

# Abort control: an Event that can be set by a keyboard listener to stop
# running automation immediately.
_abort_event = threading.Event()
_listener = None

try:
    from pynput import keyboard as _pynput_keyboard
except Exception:
    _pynput_keyboard = None


def path_to_coords(board, path: Iterable[Tuple[int, int]]) -> List[Tuple[int, int]]:
    """Convert a path of (row, col) pairs into a list of pixel coordinates.

    Args:
        board: Board instance exposing `get_cell(row, col).get_coord()`.
        path: Iterable of (row, col) integer pairs.

    Returns:
        List of (x, y) pixel coordinate tuples as returned by `get_coord()`.
    """
    coords: List[Tuple[int, int]] = []
    for r, c in path:
        cell = board.get_cell(r, c)
        coord = cell.get_coord()
        coords.append(coord)
    return coords


def perform_mouse_path(
    coords: List[Tuple[int, int]],
    move_duration: float = 0.05,
    pause_between_words: float = 0.2,
    button: str = "left",
):
    """Move the mouse along the list of coords, simulating a swiping motion.

    Behavior:
    - Moves the pointer to the first coordinate.
    - Presses mouse down and moves through remaining coords.
    - Releases the mouse at the end.

    Args:
        coords: List of (x, y) pixel positions to traverse.
        move_duration: Seconds for each move call to take (smaller = faster).
        pause_between_words: Pause after finishing the path.
        button: Mouse button name for pyautogui (default "left").
    """

    if not coords:
        return

    # Helper: smooth move for pynput controller (interpolates positions)
    def _controller_move_to(ctrl, tx, ty, duration_sec):
        try:
            start_x, start_y = ctrl.position
        except Exception:
            # If retrieving position fails, just set target directly
            ctrl.position = (int(tx), int(ty))
            return

        if duration_sec <= 0:
            ctrl.position = (int(tx), int(ty))
            return

        steps = max(1, int(duration_sec / 0.01))
        for i in range(1, steps + 1):
            # Abort check: stop movement if user asked to abort
            if _abort_event.is_set():
                return
            t = i / steps
            nx = int(start_x + (tx - start_x) * t)
            ny = int(start_y + (ty - start_y) * t)
            ctrl.position = (nx, ny)
            time.sleep(duration_sec / steps)


    ctrl = _PynputController()
    first_x, first_y = coords[0]
    _controller_move_to(ctrl, first_x, first_y, max(0.01, move_duration))

    if len(coords) == 1:
        # Single point -> click
        btn = _PynputButton.left if button == "left" else _PynputButton.right
        ctrl.click(btn)
        time.sleep(pause_between_words)
        return

    btn = _PynputButton.left if button == "left" else _PynputButton.right
    ctrl.press(btn)
    time.sleep(0.01)
    try:
        for x, y in coords[1:]:
            if _abort_event.is_set():
                break
            _controller_move_to(ctrl, x, y, max(0.005, move_duration))
    finally:
        try:
            ctrl.release(btn)
        except Exception:
            # Best-effort release; ignore errors during cleanup
            pass

    time.sleep(pause_between_words)
    return


def start_abort_listener(hotkey: str = "esc"):
    """Start a background keyboard listener that sets the abort flag.

    By default pressing `Escape` will abort. If pynput.keyboard is not
    available this is a no-op and a message is printed.
    """
    global _listener
    if _pynput_keyboard is None:
        print("Abort hotkey unavailable: pynput.keyboard not installed")
        return

    if _listener is not None and _listener.running:
        return

    def _on_press(key):
        try:
            if hotkey.lower() == "esc" and key == _pynput_keyboard.Key.esc:
                print("Abort requested: stopping automation")
                _abort_event.set()
                # stop listener after setting event
                return False
        except Exception:
            pass

    _listener = _pynput_keyboard.Listener(on_press=_on_press)
    _listener.daemon = True
    _listener.start()


def stop_abort_listener():
    """Stop the background keyboard listener if running."""
    global _listener
    try:
        if _listener is not None:
            _listener.stop()
    except Exception:
        pass
    _listener = None


def is_aborted() -> bool:
    """Return True if an abort has been requested."""
    return _abort_event.is_set()


def set_abort():
    """Programmatically set the abort flag."""
    _abort_event.set()


def clear_abort():
    """Clear the abort flag so automation can run again."""
    _abort_event.clear()


def play_answers(
    board,
    answers: Dict[str, List[Tuple[int, int]]],
    words: Optional[Iterable[str]] = None,
    move_duration: float = 0.5,
    pause_between_words: float = 0.2,
    button: str = "left",
    enable_abort_hotkey: bool = True,
):
    """Play a set of answers (from `board.find_words()`) as mouse movements.

    Args:
        board: Board instance.
        answers: Mapping from word (string) to path (list of (row,col)).
        words: Optional iterable of word strings specifying play order. If
            omitted, words are played in iteration order of `answers`.
        move_duration: Speed parameter passed to `perform_mouse_path`.
        pause_between_words: Pause after each word.
        dry_run: Force dry-run mode. If None and `pyautogui` absent, dry-run is used.
        hold_down: Whether to hold down mouse button while dragging.
        button: Mouse button to use.
    """
    sequence = list(words) if words is not None else list(answers.keys())

    # Optionally start the abort hotkey listener so the user can press
    # Escape to stop playback. Clear any prior abort state first.
    if enable_abort_hotkey:
        clear_abort()
        start_abort_listener()

    for w in sequence:
        if _abort_event.is_set():
            print("Automation aborted by user; stopping playback")
            break
        if w not in answers:
            print(f"Skipping unknown word: {w}")
            continue
        path = answers[w]
        coords = path_to_coords(board, path)
        print(f"Playing word '{w}' with {len(coords)} points")
        perform_mouse_path(
            coords,
            move_duration=move_duration,
            pause_between_words=pause_between_words,
            button=button,
        )
        if _abort_event.is_set():
            print("Automation aborted by user; stopping playback")
            break

    # Stop the hotkey listener if we started it
    if enable_abort_hotkey:
        stop_abort_listener()
