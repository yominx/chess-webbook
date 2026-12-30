"""Extract the two columns' diagrams and raw English OCR from the 1927 scan."""
import argparse
import json
import os
from pathlib import Path
import subprocess

import chess
import cv2 as cv
import numpy as np
import pymupdf

# Hand-labelled exemplar squares, grouped by diagram in reading order.
EXAMPLES = {
    42: '-b8 -c7 qd8 rf8 kg8 pf7 bg7 ph6 bd5 Qe3 Rg3 Pf2 Pg2 Ph2 Rf1 Kg1',
    43: 'rc5 kh8', 44: 'Ka8 Nc6 qd5', 45: 'ne5 Ke1 Qd1',
    46: 'ra8 nb8 Bb2 Pd3 Rg7', 47: 'Bg5 Nf3', 48: '-a5 -d4 ng8 bh5 Bb3',
    49: 'Kf2 Ng3', 50: 'Bc4', 52: 'Qg6',
}
COUNTS = [4, 3, 1, 2, 2, 1, 0, 2, 2, 1]


def extract(pdf, output):
    boards = {}
    for page, count in enumerate(COUNTS, 33):
        pix = pdf[page + 29].get_pixmap(dpi=145)
        png = pix.tobytes("png")
        raw = subprocess.check_output(
            ['tesseract', 'stdin', 'stdout', '-l', 'eng'], input=png,
            env={**os.environ, 'OMP_THREAD_LIMIT': '1'})
        (output / f'{page}.txt').write_bytes(raw)
        image = cv.imdecode(np.frombuffer(png, np.uint8), cv.IMREAD_GRAYSCALE)
        mask = cv.threshold(image, 175, 255, cv.THRESH_BINARY_INV)[1]
        contours = cv.findContours(mask, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)[0]
        boxes = [(x, y, w, h) for x, y, w, h in map(cv.boundingRect, contours)
                 if 240 < w < 300 and 240 < h < 300]
        if len(boxes) != count:
            raise ValueError(f'Check board detection on p. {page}: {boxes}')
        for x, y, w, h in sorted(boxes, key=lambda box: (box[0] > 300, box[1])):
            grid = cv.resize(image[y+5:y+h-5, x+5:x+w-5], (256, 256))
            cells = grid.reshape(8, 32, 8, 32).transpose(0, 2, 1, 3).reshape(64, 32, 32)
            boards[42 + len(boards)] = {
                chess.square_name(i ^ 56): cv.GaussianBlur(cell, (5, 5), 1.05).astype('float32')
                for i, cell in enumerate(cells)}
    return boards


def recognize(boards):
    templates = [(s[0], boards[g][s[1:]][4:-4, 4:-4])
                 for g, labels in EXAMPLES.items() for s in labels.split()]
    for g, cells in boards.items():
        board = chess.Board(None)
        for square, cell in cells.items():
            if cell[6:-6, 6:-6].std() < 8:
                continue
            score, piece = max((cv.matchTemplate(cell[1:-1, 1:-1], ref,
                                cv.TM_CCOEFF_NORMED).max(), k) for k, ref in templates)
            if score >= .68 and piece != '-':
                board.set_piece_at(chess.parse_square(square), chess.Piece.from_symbol(piece))
        yield g, board.board_fen()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('pdf')
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with pymupdf.open(args.pdf) as pdf:
        positions = dict(recognize(extract(pdf, args.output)))
    (args.output / 'detected.json').write_text(json.dumps(positions, indent=2) + '\n')
