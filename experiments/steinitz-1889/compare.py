"""Compare scan occupancy with the replayed scores, including adjacent plies."""
import json
from pathlib import Path

import chess
import cv2 as cv
import numpy as np
import pymupdf

BOOK = Path(__file__).resolve().parents[2] / 'books/steinitz-1889'
CAPTIONS = {1: 53, 2: 47, 3: 151, 4: 31, 5: 41, 6: 69, 7: 61, 8: 65, 9: 104, 10: 49, 11: 25, 12: 113,
            13: 81, 14: 49, 15: 72, 16: 91, 17: 41, 18: 43, 19: 61, 20: 48}


def diagrams(page):
    scale = 1200 / page.rect.width
    pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale))
    image = cv.imdecode(np.frombuffer(pix.tobytes('png'), np.uint8), cv.IMREAD_GRAYSCALE)
    mask = cv.threshold(image, 175, 255, cv.THRESH_BINARY_INV)[1]
    contours = cv.findContours(mask, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)[0]
    boxes = [box for box in map(cv.boundingRect, contours)
             if 500 < box[2] < 540 and 500 < box[3] < 540]
    if len(boxes) != 4:
        raise ValueError(f'Unexpected layout on PDF page {page.number + 1}')
    for x, y, w, h in sorted(boxes, key=lambda a: (a[1] > 900, a[0])):
        # Ignore the double border, then sample only the centre of each cell.
        board = cv.resize(image[y+17:y+h-17, x+17:x+w-17], (480, 480))
        cells = board.reshape(8, 60, 8, 60).transpose(0, 2, 1, 3).reshape(64, 60, 60)
        yield {i ^ 56 for i, tile in enumerate(cells)
               if cv.GaussianBlur(tile, (7, 7), 2)[12:-12, 12:-12].std() > 16}


def main():
    lines = json.loads((BOOK / 'lines/steinitz-1889.json').read_text())
    with pymupdf.open(BOOK / 'original/modernchessinstr00stei.pdf') as pdf:
        for page in (168, 172, 176, 180, 184):
            for game, detected in enumerate(diagrams(pdf[page + 31]), page - 167):
                if game not in CAPTIONS:
                    continue
                line = lines[str(game)]
                board = chess.Board(line['f'])
                for ply, uci in enumerate(line['m'], 1):
                    board.push_uci(uci)
                    if abs(ply - CAPTIONS[game]) <= 1:
                        diff = sorted(detected ^ board.piece_map().keys())
                        print(game, ply, line['s'][ply-1], *map(chess.square_name, diff))


if __name__ == '__main__':
    main()
