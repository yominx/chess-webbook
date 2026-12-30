"""Build the reviewed sample with the repository viewer and independent line IDs."""
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

import chess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from build import build_book

FIXES = {46: '-a5', 47: '-f8 -d6', 49: '-h6', 50: 'Ra1', 51: 'Qc3', 56: 'Rh6', 59: 'Qh4'}
# The author sometimes describes a move in words. These lines include the
# intervening moves needed to replay the printed examples.
MOVES = {
    42: 'Qxh6 Qf6 Qxf6', 43: 'Qb8+ Kh7 Qa7+', 44: '', 45: 'd4',
    46: 'Rxc7+ Kg8 Rg7+ Kh8 Rxb7+', 146: 'Rxc7+ Rf6', 47: 'Ne4+',
    48: 'Nxe5 Bxd1 Bxf7+ Ke7 Nd5#', 49: 'Ne2 Ra4 Nxd4 Rxd4 Ke3', 50: 'd4',
    51: 'Qxc5+ Nxc5 Nxd4', 52: 'Bxf7+ Kf8 Be7+ Kxe7 Qxg7',
    53: 'Rd4 Kf8 c4 Rb8', 153: 'Rd4 Kf8 c4 dxc4 Rxd8+',
    54: 'a4 Ke6 a5 Kd6 a6 Kc6 a7 Kb7 Kxd5 Kxa7 Kxe4', 55: 'exd8=N+',
    56: 'Rh7+ Kd8 Ke6', 57: 'Rc3', 58: 'Ra3',
    59: 'Ra2 Qg5+ Kh1 Qh6+ Kg1 Qg6+ Kh2 Qh7+ Kg1 Qb1+',
    159: 'Ra2 Qg5+ Kh1 Qh6+ Kg1 Qg6+ Kh2 Qh7+ Kg1 Qg8+',
    259: 'Qd4+ Kh1 Qh8+ Kg1 Qh4',
}


def positions():
    raw = json.loads((HERE / 'detected.json').read_text())
    for key, placement in raw.items():
        g = int(key)
        board = chess.Board(None)
        board.set_board_fen(placement)
        for edit in FIXES.get(g, '').split():
            piece = None if edit[0] == '-' else chess.Piece.from_symbol(edit[0])
            board.set_piece_at(chess.parse_square(edit[1:]), piece)
        yield g, board.board_fen()


def replay(i, placement):
    turn = 'b' if i in (47, 59, 159) else 'w'
    board = chess.Board(f'{placement} {turn} - - 0 1')
    if not board.is_valid():
        raise ValueError(i)
    line = dict(f=board.fen(), n=board.ply(), t=f'Diagram {i % 100}', s=[], m=[])
    parents = {146: [46, 1], 153: [53, 3], 159: [59, 9]}
    if i in parents:
        line["u"] = parents[i]
    for san in MOVES[i].split():
        move = board.parse_san(san)
        if board.san(move) != san:
            raise ValueError((i, san, board.san(move)))
        line['m'].append(move.uci())
        line['s'].append(san)
        board.push(move)
    return line


def render(folder):
    diagrams = dict(positions())
    lines = {str(i): replay(i, diagrams[i % 100]) for i in MOVES}
    text = (HERE / 'excerpt.md').read_text()
    if list(map(int, re.findall(r'^@(\d+)$', text, re.M))) != list(range(42, 60)):
        raise ValueError('Diagram sequence')
    for g, fen in diagrams.items():
        caption = f'Diagram {g}'
        if g not in (44, 55, 59):
            caption += ' · ' + ('Black' if g == 47 else 'White') + ' to move'
        text = text.replace(f'@{g}\n', f'::: board #g{g} line={g}.0\nfen: {fen}\n{caption}\n:::\n')
    for label, key, ply in re.findall(r'\[([^\[\]]+)\]\(m:(\d+)\.(\d+)\)', text):
        san = lines[key]['s'][int(ply)-1]
        if re.sub(r'^\d+\.+', '', label) != san:
            raise ValueError((key, label, san))
    name = 'lasker-en-sample'
    (folder / 'lines').mkdir()
    (folder / 'chapters').mkdir()
    (folder / 'lines' / (name + '.json')).write_text(json.dumps(lines))
    (folder / 'book.toml').write_text((HERE / 'book.toml').read_text())
    outline = []
    chapters = re.split(r'(?=^## )', text, flags=re.M)
    for n, page in enumerate((33, 35, 38), 1):
        chapter = chapters[n]
        title, anchor = re.match(r'## (.*?) \{#([\w-]+)\}', chapter).groups()
        outline.append(dict(t=title, h=anchor, l=0, p=page))
        if n == 1:
            chapter = chapters[0] + chapter
        meta = f'+++\ntitle = "{title}"\npage = {page}\n+++\n\n'
        (folder / 'chapters' / f'{n}.md').write_text(meta + chapter)
    (folder / 'outline.json').write_text(json.dumps(outline))
    filename = name + '.html'
    html = build_book(folder)[filename]
    # Keep sample navigation within the excerpt and out of the main shelf history.
    html = html.replace('min="1" max="42"', 'min="33" max="42"')
    html = html.replace("Math.max(1,Math.min(NP,", "Math.max(33,Math.min(NP,")
    html = html.replace("'wb-recent'", "'lm-en-33-42-recent'")
    (ROOT / 'pages' / filename).write_bytes(html.encode())


if __name__ == '__main__':
    with TemporaryDirectory() as work:
        render(Path(work))
