"""기존 파일을 읽어 새 기보 JSON과 Markdown 링크를 출력한다. 파일을 수정하지 않는다."""
import argparse
import json
from pathlib import Path

import chess


def prepare(lines, title, tokens, fen=None, branch=None):
    key = max(map(int, lines), default=0) + 1
    record = {"t": title, "s": [], "m": []}
    if branch:
        parent, offset = branch.split(".")
        line = lines[parent]
        i = int(offset)
        if not 0 <= i <= len(line["m"]) or "(생략)" in line["s"][:i]:
            raise ValueError("분기 지점이 범위 밖이거나 생략된 수를 지납니다")
        board = chess.Board(line["f"])
        for move in line["m"][:i]:
            board.push_uci(move)
        if not board.is_valid() or board.ply() != line["n"] + i:
            raise ValueError("부모 기보의 FEN과 수 번호를 확인하세요")
        record["u"] = [int(parent), i]
    else:
        if not fen or len(fen.split()) != 6:
            raise ValueError("차례와 수 번호를 포함한 여섯 필드 FEN이 필요합니다")
        board = chess.Board(fen)
    if not board.is_valid():
        raise ValueError("유효하지 않은 시작 국면입니다")
    record.update(f=board.fen(), n=board.ply())
    links = []
    for j, token in enumerate(tokens, 1):
        san = token.rstrip("!?")
        move = board.parse_san(san)
        if not move or board.san(move) != san:
            raise ValueError(f"{token} 표기 확인, 표준 SAN은 {board.san(move)}")
        prefix = ""
        if board.turn or j == 1:
            prefix = str(board.fullmove_number) + ("." if board.turn else "...")
        links.append(f"[{prefix}{token}](m:{key}.{j})")
        record["s"].append(san)
        record["m"].append(move.uci())
        board.push(move)
    return {str(key): record}, " ".join(links) + " {.m}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, help="대상 출력의 기존 lines/*.json")
    parser.add_argument("--title", required=True)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--fen")
    source.add_argument("--branch", help="부모 기보 번호.이미 둔 반수")
    parser.add_argument("--moves", required=True, nargs="+", help="번호 없는 표준 SAN")
    args = parser.parse_args()
    try:
        lines = json.loads(args.file.read_text(encoding="utf-8"))
        entry, links = prepare(lines, args.title, args.moves, args.fen, args.branch)
    except (ValueError, KeyError, OSError) as exc:
        parser.error(f"입력 확인 필요 ({exc})")
    print(json.dumps(entry, ensure_ascii=False))
    print(links)


if __name__ == "__main__":
    main()
