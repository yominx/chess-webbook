#!/usr/bin/env python3
"""기보·본문의 수·변형의 복귀 위치·도해 검사. Python 3.11 이상, pip install chess."""
from collections import Counter
import json
from pathlib import Path
import re
import sys
import tomllib

import chess

if __package__:
    from .notation import LINK, MOVE_LABEL
else:
    from notation import LINK, MOVE_LABEL

ROOT = Path(__file__).resolve().parents[1]
FIGURE = re.compile(r"^::: board #(\S+)(.*)\nfen: (\S+)", re.M)


def position(board):
    # 교재에서는 수 번호를 새로 매기기도 한다. 실제 앙파상 가능 여부는 구분한다.
    return tuple(board.fen().split()[:4])


def replay(line, counts):
    board = chess.Board(line["f"])
    if (line["n"] % 2 == 0) != board.turn:
        raise ValueError("첫 수의 번호와 둘 차례가 다릅니다")
    if len(line["s"]) != len(line["m"]):
        raise ValueError("SAN과 UCI의 개수가 다릅니다")
    for k in (*line.get("examples", []), *line.get("x", [])):
        if not 0 <= k < len(line["m"]) or line["m"][k] == "0000":
            raise ValueError(f"보충 수의 위치를 확인하세요 ({k})")
    counts["examples"] += len(line.get("examples", []))
    # 일부 교재는 킹을 빼고 설명한다. 완전한 실전 국면으로 집계하지 않는다.
    if not board.is_valid():
        if all(len(board.pieces(chess.KING, color)) == 1 for color in chess.COLORS):
            raise ValueError(f"유효하지 않은 시작 국면 {line['f']}")
        counts["partial"] += 1
    positions = [position(board)]
    after_gap = False
    for i, (san, uci) in enumerate(zip(line["s"], line["m"]), 1):
        if san == "(생략)":
            if uci != "0000" or board.is_check():
                raise ValueError(f"{i}반수: 체크를 무시하거나 생략 표시가 잘못되었습니다")
            # 원서가 상대의 수를 생략한 계획을 기술한다. 뷰어와 같이 기물은 그대로 둔다.
            board.push(chess.Move.null())
            after_gap = True
            counts["gaps"] += 1
        else:
            move = board.parse_san(san)
            if not move or move.uci() != uci or board.san(move) != san:
                raise ValueError(f"{i}반수: {san} / {uci} 확인 필요 (재생 {board.san(move)} / {move.uci()})")
            board.push(move)
            counts["moves"] += 1
            counts["after_gap"] += after_gap
        positions.append(position(board))
    return positions


def check_output(lines, chapters, counts):
    errors, positions = [], {}
    for key, line in lines.items():
        counts["lines"] += 1
        try:
            positions[key] = replay(line, counts)
        except (ValueError, KeyError) as exc:
            errors.append(f"기보 {key}: {exc}")

    def at(key, i):
        stack = positions.get(key, [])
        return stack[i] if 0 <= i < len(stack) else None

    for key, line in lines.items():
        if "u" not in line or key not in positions:
            continue
        parent, i = line["u"]
        counts["returns"] += 1
        # 라스커 등 일부 변형은 갈라지기 전 수순도 포함한다.
        if at(str(parent), i) not in positions[key]:
            errors.append(f"기보 {key}: 복귀 지점 {parent}.{i}의 국면이 변형에 없습니다")
        seen, lookup = set(), key
        while lookup in lines and "u" in lines[lookup]:
            if lookup in seen:
                errors.append(f"기보 {key}: 복귀 링크가 순환합니다")
                break
            seen.add(lookup)
            lookup = str(lines[lookup]["u"][0])

    for name, text in chapters:
        for match in LINK.finditer(text):
            label, key, i = match[1], match[2], int(match[3])
            if at(key, i) is None:
                errors.append(f"{name}: 재생할 수 없는 링크 {match[0]}")
                continue
            counts["links"] += 1
            parsed = MOVE_LABEL.fullmatch(label)
            if i and parsed and not re.fullmatch("[a-h][1-8]", label):
                number, marks = parsed.groups("")
                line = lines[key]
                ply = line["n"] + i - 1
                if number and number[0].isdigit():
                    if int(number.split(".")[0]) != ply // 2 + 1 or (number.count(".") > 1) != bool(ply % 2):
                        errors.append(f"{name}: 수 번호 확인 필요 {match[0]}")
                if number + line["s"][i - 1] + marks != label:
                    errors.append(f"{name}: 기보와 다른 표기 {match[0]}")
        if len(FIGURE.findall(text)) != len(re.findall(r"^::: board ", text, re.M)):
            errors.append(f"{name}: 도해의 이름 또는 FEN이 없습니다")
        for fig, attrs, fen in FIGURE.findall(text):
            try:
                chess.BaseBoard(fen)
            except ValueError as exc:
                errors.append(f"{name} #{fig}: {exc}")
            link = re.search(r"\bline=(\d+)\.(\d+)\b", attrs)
            if not link:
                if "line=" in attrs:
                    errors.append(f"{name} #{fig}: 도해의 기보 주소를 확인하세요")
                counts["static"] += 1
                continue
            counts["figures"] += 1
            pos = at(link[1], int(link[2]))
            if not pos or pos[0] != fen:
                errors.append(f"{name} #{fig}: {link[0]}에 해당하는 국면이 없거나 다릅니다")
    return errors


def main():
    errors, counts = [], Counter()
    for meta in sorted((ROOT / "books").glob("*/book.toml")):
        book = meta.parent
        for output in tomllib.loads(meta.read_text(encoding="utf-8"))["output"]:
            # 각 권의 파일 안에서만 찾는다. 번호가 같은 다른 권에 연결해서는 안 된다.
            path = book / "lines" / Path(output["file"]).with_suffix(".json")
            lines = json.loads(path.read_text(encoding="utf-8"))
            chapters = ((name, (book / "chapters" / name).read_text(encoding="utf-8"))
                        for name in output["chapters"])
            errors.extend(f"{path.name} {e}" for e in check_output(lines, chapters, counts))
    print(f"기보 {counts['lines']}개, {counts['moves']}반수, 복귀 {counts['returns']}개, "
          f"본문 링크 {counts['links']}개, 연결 도해 {counts['figures']}개, 독립 도해 {counts['static']}개")
    print(f"불완전한 시작 국면 {counts['partial']}개, 보충 예시 {counts['examples']}수, "
          f"생략 {counts['gaps']}곳, 생략 뒤 {counts['after_gap']}반수 검사, 오류 {len(errors)}개")
    if errors:
        sys.exit("\n".join(errors))


if __name__ == "__main__":
    main()
