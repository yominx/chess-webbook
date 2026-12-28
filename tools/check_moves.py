#!/usr/bin/env python3
"""기보가 규칙에 맞는지, 도해가 기보의 국면과 같은지 검사한다.  준비: pip install chess"""
import json, re, sys
from pathlib import Path

import chess

errors, total, skipped, figures = [], 0, 0, 0
for path in sorted((Path(__file__).resolve().parents[1] / "books").glob("*/lines/*.json")):
    book, position = path.parent.parent, {}
    for key, line in json.loads(path.read_text(encoding="utf-8")).items():
        total += 1
        try:
            board = chess.Board(line["f"])
            position[key, 0] = board.board_fen()
            if len(line["s"]) != len(line["m"]):
                raise ValueError("s 와 m 의 개수가 다릅니다")
            for i, (san, uci) in enumerate(zip(line["s"], line["m"]), 1):
                if san == "(생략)":  # 원문이 수순을 건너뛴 곳: 이후는 재생해 볼 수 없다
                    skipped += 1
                    break
                move = board.parse_san(san)
                if move.uci() != uci:
                    raise ValueError(f"{san} 과 {uci} 가 다른 수입니다")
                board.push(move)
                position[key, i] = board.board_fen()
        except ValueError as e:
            errors.append(f"{path.name} 기보 {key}: {e}")
    for md in sorted((book / "chapters").glob("*.md")):
        for name, l, i, fen in re.findall(r"^::: board #(\S+).*? line=(\d+)\.(\d+).*\nfen: (\S+)", md.read_text(encoding="utf-8"), re.M):
            if (l, int(i)) in position:
                figures += 1
                if position[l, int(i)] != fen:
                    errors.append(f"{md.name} 도해 #{name}: 기보 {l}.{i} 의 국면과 다릅니다")
print(f"기보 {total}개(중간에 '(생략)'이 있는 것 {skipped}개), 도해 {figures}개 검사, 오류 {len(errors)}개")
if errors:
    sys.exit("\n".join(errors))
