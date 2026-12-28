#!/usr/bin/env python3
"""번역 초고(.txt)를 웹북 원고(chapters/*.md, lines/*.json, outline.json)로 바꾼다.
모든 수를 실제로 두어 보며 검사한다.   준비: pip install chess

  python tools/import_book.py books/책이름 초고1.txt 초고2.txt ...

초고 문법
  #ch 파일.md | 장 제목 | 시작 쪽 | 끝 쪽   (파일 이름에 title 이 있으면 표지)
  ^이름 [FEN] | 체스판 제목        새 본선 시작(FEN 을 빼면 처음 배치)
  ^이름 < 부모:5w | 제목           부모 본선의 백 5수 직전에서 갈라지는 본선
  ! 1.e4 e5 2.Nf3                  본선 수순
  > 9b | 설명                      흑 9수 직후의 도해(0 = 시작 국면)
  @ 배치 | 그림 | 글자 | 설명       기보와 이어지지 않는 도해. 빈 판은 -, 쓰지 않는 칸은 비운다
                                   그림: l-a1-h8 선, a-d4-h8 화살표, r-c3-f6 테두리, h-c3-f6 빗금, o-d4-2 원
  {{5.d4 exd4}}                    문장 속 변화. 수 번호로 갈라지는 곳을 찾는다
  {{+7.Qd3}}                       바로 앞 변화에서 다시 갈라지는 변화
그 밖의 줄은 그대로 원고에 들어간다.
"""
import json, re, sys
from pathlib import Path

import chess

NUM = re.compile(r"(\d+)(\.\.\.|\.)")


class Line:
    def __init__(self, key, board, ply, title, up=None):
        self.key, self.fen, self.ply, self.title, self.up = key, board.fen(), ply, title, up
        self.boards, self.san, self.uci = [board.copy(stack=False)], [], []

    def push(self, san, where):
        b = self.boards[-1].copy(stack=False)
        try:
            mv = b.parse_san(san.rstrip("!?"))
        except ValueError as e:
            sys.exit(f"{where}: {e}\n  지금까지: {' '.join(self.san)}\n{b}")
        s = b.san(mv)
        given = san.rstrip("!?")
        if s.rstrip("+#") != given.rstrip("+#") or s[-1:] in "+#" and s[-1] != given[-1]:
            marks = san[len(given):]
            print(f"{where}: {san} 를 {s}{marks} 로 고쳤습니다")
            san = s + marks
        b.push(mv)
        self.boards.append(b); self.san.append(san); self.uci.append(mv.uci())
        return san

    def at(self, ply, where):
        i = ply - self.ply
        if not 0 <= i < len(self.boards):
            sys.exit(f"{where}: {self.title} 본선에 그 위치가 없습니다 (ply {ply})")
        return i

    def data(self):
        d = {"f": self.fen, "n": self.ply, "m": self.uci, "s": [x.rstrip("!?") for x in self.san], "t": self.title}
        return d | ({"u": self.up} if self.up else {})


def ply_of(num, black):
    return 2 * (int(num) - 1) + bool(black)


def token_ply(tok):
    m = re.fullmatch(r"(\d+)([wb])", tok)
    return ply_of(m[1], m[2] == "b")


def play(line, text, where):
    """수순을 두고 [표시 문자열] 을 돌려준다. 번호와 차례가 맞는지도 본다."""
    out = []
    for tok in text.split():
        if tok == "e.p.":
            out.append(tok); continue
        m = re.match(NUM, tok)
        if m and ply_of(m[1], m[2] == "...") != line.ply + len(line.san):
            sys.exit(f"{where}: 수 번호가 맞지 않습니다: {tok}")
        san = line.push(tok[m.end():] if m else tok, where)
        out.append(f"[{m[0] if m else ''}{san}](m:{line.key}.{len(line.san)})")
    return " ".join(out)


def main():
    folder, sources = Path(sys.argv[1]), sys.argv[2:]
    rows = [(f"{s}:{i}", l) for s in sources for i, l in enumerate(Path(s).read_text(encoding="utf-8").split("\n"), 1)]
    games, order, cur = {}, [], None
    lines = {}

    def new(board, ply, title, up=None):
        l = Line(len(lines) + 1, board, ply, title, up)
        lines[l.key] = l
        return l

    shown = {}
    for w, l in rows:  # 1회전: 본선
        if l.startswith("^"):
            head, title = [x.strip() for x in l[1:].split("|")]
            if "<" in head:
                name, src = [x.strip() for x in head.split("<")]
                parent, tok = src.split(":")
                p = games[parent]; i = p.at(token_ply(tok), w)
                cur = new(p.boards[i], p.ply + i, title, [p.key, i])
            else:
                name, _, fen = head.partition(" ")
                b = chess.Board(fen) if fen else chess.Board()
                cur = new(b, 2 * (b.fullmove_number - 1) + (not b.turn), title)
            if name in games:
                sys.exit(f"{w}: 이름이 겹칩니다: {name}")
            games[name] = cur; shown[w] = cur
        elif l.startswith("! "):
            shown[w] = play(cur, l[2:], w)
    chapters, outline, body, page = [], [], None, None
    tid = fid = 0
    last = None

    def variation(m, where):
        nonlocal last
        text = m[1]
        base = cur
        if text.startswith("+"):
            base, text = last, text[1:]
        n = re.match(NUM, text)
        if not n:
            sys.exit(f"{where}: 변화는 수 번호로 시작해야 합니다: {text}")
        i = base.at(ply_of(n[1], n[2] == "..."), where)
        last = new(base.boards[i], base.ply + i, base.title, [base.key, i])
        return play(last, text, where)

    raw = False
    for w, l in rows:  # 2회전: 원고
        if l.startswith("#ch "):
            name, title, p0, p1 = [x.strip() for x in l[4:].split("|")]
            body = []; page = p0
            chapters.append((name, title, p0, p1, body))
            if "title" in name:  # 표지는 제목 줄이 없으므로 장 자체를 가리킨다
                outline.append({"t": title, "p": int(p0), "l": 0, "h": f"ch{len(chapters) - 1}"})
        elif l.startswith("^"):
            cur = last = shown[w]
        elif l.startswith("! "):
            tid += 1; body.append(f"{shown[w]} {{#t{tid} .m}}")
        elif l.startswith("> "):
            tok, cap = [x.strip() for x in l[2:].split("|")]
            i = 0 if tok == "0" else cur.at(token_ply(tok) + 1, w)
            fid += 1
            side = "백" if cur.boards[i].turn else "흑"
            body.append(f"::: board #g{fid} line={cur.key}.{i}\nfen: {cur.boards[i].board_fen()}\n**도해 {fid}** {cap}{'. ' if cap else ''}{side} 차례\n:::")
        elif l.startswith("@ "):
            place, draw, lab, cap = [x.strip() for x in l[2:].split("|")]
            place = "8/8/8/8/8/8/8/8" if place == "-" else place
            chess.BaseBoard(place)
            fid += 1
            opts = (f" draw={draw}" if draw else "") + (f" x={lab}" if lab else "")
            body.append(f"::: board #g{fid}{opts}\nfen: {place}\n**도해 {fid}** {cap}\n:::")
        elif l.startswith(":::") or raw:
            if l == ":::":
                raw = False; body[-1] += "\n:::"
            elif l.startswith(":::"):
                raw = True; body.append(l)
            else:
                body[-1] += "\n" + re.sub(r"\{\{(.*?)\}\}", lambda m: variation(m, w), l)
        elif l.strip():
            t = re.sub(r"\{\{(.*?)\}\}", lambda m: variation(m, w), l)
            if m := re.fullmatch(r"\[\[page (\d+)\]\]", l):
                page = m[1]; body.append(l); continue
            if t.startswith("<table"):
                body.append(t); continue
            tid += 1
            if m := re.match(r"(#{2,3}) (.*)", t):
                outline.append({"t": m[2], "p": int(page), "l": len(m[1]) - 2, "h": f"t{tid}"})
            c = re.search(r" \{(\.\w+)\}$", t)
            body.append(t[: c.start()] + f" {{#t{tid} {c[1]}}}" if c else t + f" {{#t{tid}}}")
            if pg := re.findall(r"\[\[p(\d+)\]\]", t):
                page = pg[-1]
    (folder / "chapters").mkdir(parents=True, exist_ok=True); (folder / "lines").mkdir(exist_ok=True)
    q = lambda s: json.dumps(s, ensure_ascii=False)
    for name, title, p0, p1, body in chapters:
        (folder / "chapters" / name).write_text(
            f"+++\ntitle = {q(title)}\npage = {p0}\n+++\n\n" + "\n\n".join(body) + "\n", encoding="utf-8", newline="\n")
    (folder / "lines" / f"{folder.name}.json").write_text(
        "{\n" + ",\n".join(f'"{k}": {q(v.data())}' for k, v in lines.items()) + "\n}\n", encoding="utf-8", newline="\n")
    (folder / "outline.json").write_text("[\n" + ",\n".join(map(q, outline)) + "\n]\n", encoding="utf-8", newline="\n")
    print(f"장 {len(chapters)}, 기보 {len(lines)}, 수 {sum(len(l.san) for l in lines.values())}, 도해 {fid}")


main()
