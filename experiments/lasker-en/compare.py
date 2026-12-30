"""Compare the raw OCR to the edited sample, including intentional notation edits."""
from difflib import SequenceMatcher
import json
from pathlib import Path
import re
import sys

import chess
from render import HERE, ROOT, positions


def squares(placement):
    board = chess.Board(None)
    board.set_board_fen(placement)
    return [board.piece_at(s) for s in chess.SQUARES]


def compare(folder):
    chapters = ROOT / "books/laskers-manual/chapters"
    reference = {}
    for path in chapters.glob("01-*.md"):
        for g, fen in re.findall(r"^::: board #g(\d+).*?\nfen: (\S+)", path.read_text(), re.M):
            reference[g] = squares(fen)
    raw = json.loads((folder / "detected.json").read_text())
    if raw != json.loads((HERE / "detected.json").read_text()):
        raise ValueError("Detection differs from the saved run. Review fixes before rendering.")
    errors = 0
    for g, fixed in positions():
        expected = reference[str(g)]
        actual = squares(raw[str(g)])
        diff = [chess.square_name(i) for i in chess.SQUARES if actual[i] != expected[i]]
        if diff:
            print(g, *diff)
        errors += len(diff)
        if squares(fixed) != expected:
            raise ValueError(f"Review diagram {g}")
    print(f"Different squares before correction: {errors}/{64 * len(raw)}")

    text = (HERE / "excerpt.md").read_text()
    text = re.sub(r"^(?:## |@).*", "", text, flags=re.M)
    text = re.sub(r"\[([^\[\]]+)\]\(m:[\d.]+\)", r"\1", text)
    pages = re.split(r"\[\[p(?:age )?\d+\]\]", text)[1:]
    if len(pages) != 10:
        raise ValueError("Page boundaries changed")
    counts = [0, 0, 0]
    for p, edited in enumerate(pages, 33):
        ocr = (folder / f"{p}.txt").read_text()
        ocr = re.sub(r"LASKER.S MANUAL OF CHESS", "", ocr)
        ocr = re.sub(rf"^\s*{p}\s*$", "", ocr, flags=re.M)
        ocr = re.sub(r"(?<=[a-z])-\s*\n(?=[a-z])", "", ocr)
        a, b = [re.findall(r"[a-z0-9]+", s.lower()) for s in (ocr, edited)]
        matches = SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks()
        for i, value in enumerate((len(a), len(b), sum(m.size for m in matches))):
            counts[i] += value
    print("Raw tokens, reviewed tokens, aligned tokens:", *counts)


if __name__ == "__main__":
    compare(Path(sys.argv[1]))
