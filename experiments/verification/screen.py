"""웹북의 기보별 국면 검사 기록을 만든다. 설치 및 판정 기준은 README.md 참조."""
import argparse
from collections import Counter
from contextlib import ExitStack
import json
from pathlib import Path
import sys

import chess
import chess.engine
import chess.syzygy

ROOT = Path(__file__).resolve().parents[2]
NODES = 40_000


def analyse(engine, tablebase, board):
    if board.is_game_over():
        return {"terminal": True, "cp": 0 if not board.is_checkmate()
                else -100000 if board.turn else 100000}
    if tablebase and len(board.piece_map()) <= 7 and not board.castling_rights:
        try:
            return {"wdl": tablebase.probe_wdl(board) * (1 if board.turn else -1)}
        except KeyError:
            pass
    result = engine.analyse(board, chess.engine.Limit(nodes=NODES), game=object())
    score = result["score"].white()
    return {"cp": score.score(mate_score=100000), "mate": score.mate(),
            "d": result["depth"], "bound": "lowerbound" in result or "upperbound" in result}


def code(result):
    if "wdl" in result:
        return "BbDwW"[result["wdl"] + 2]
    if result.get("terminal"):
        return "T+" if result["cp"] > 0 else "T-" if result["cp"] < 0 else "T="
    v = result.get("mate")
    number = "M" + str(v) if v is not None else str(result["cp"])
    return number + ("?" if result.get("bound") else "")


def positions(line):
    board = chess.Board(line["f"])
    for move in [None, *line["m"]]:
        if move is not None:
            board.push_uci(move)
        if not board.is_valid():
            yield None
        else:
            # 수 번호만 제외하고 반수 시계·캐슬링·앙파상은 보존한다.
            yield board.fen().rsplit(" ", 1)[0]


def rows(files, evaluate):
    unique = set()
    yield "volume\tline\tstart\tafter_each_ply"
    for file in files:
        volume = set()
        for key, line in json.loads(file.read_text(encoding="utf-8")).items():
            values = []
            for fen in positions(line):
                if fen is None:
                    values.append("-")
                else:
                    volume.add(fen)
                    values.append(code(evaluate(fen)))
            yield "\t".join([file.stem, key, values[0], " ".join(values[1:]) or "-"])
        unique.update(volume)
        print(file.stem, len(volume), file=sys.stderr)
    breakdown = Counter("Syzygy" if "wdl" in evaluate(k) else
                        "terminal" if "terminal" in evaluate(k) else "Stockfish" for k in unique)
    print("unique", len(unique), dict(breakdown), file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", default="stockfish")
    parser.add_argument("--syzygy", type=Path)
    parser.add_argument("--cache", type=Path, help="중단한 계산을 이어갈 로컬 JSONL 파일")
    parser.add_argument("--book", action="append", help="책 폴더 이름. 생략하면 전권")
    args = parser.parse_args()
    files = [p for p in sorted((ROOT / "books").glob("*/lines/*.json"))
             if not args.book or p.parent.parent.name in args.book]
    if not files:
        parser.error("검사할 기보가 없습니다")
    cache = {}
    if args.cache and args.cache.exists():
        with args.cache.open(encoding="utf-8") as f:
            cache.update(json.loads(line) for line in f)
    with ExitStack() as stack:
        log = stack.enter_context(args.cache.open("a", encoding="utf-8")) if args.cache else None
        engine = stack.enter_context(chess.engine.SimpleEngine.popen_uci(args.engine))
        engine.configure({"Threads": 1, "Hash": 16})
        tablebase = stack.enter_context(chess.syzygy.open_tablebase(args.syzygy)) if args.syzygy else None

        def evaluate(fen):
            if fen not in cache:
                cache[fen] = analyse(engine, tablebase, chess.Board(fen + " 1"))
                if log:
                    print(json.dumps([fen, cache[fen]]), file=log, flush=True)
            return cache[fen]

        for row in rows(files, evaluate):
            print(row)


if __name__ == "__main__":
    main()
