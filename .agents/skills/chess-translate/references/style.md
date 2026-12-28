# 번역 및 기보 기준

## 한국어 문체

- 본문은 ‘한다’체, 소개와 사용 안내는 ‘합니다’체를 기본으로 하되 같은 책의 앞 장을 우선한다. 저자의 단정, 추측, 반론과 독자에게 내는 과제를 구분한다.
- “백은 승리를 취하는 것이 가능하다”는 “백이 이길 수 있다”로 줄인다. “이겨야 한다”, “실전에서는 이겼다”, “강제로 이긴다”는 서로 구별한다. 주어가 헷갈리면 백과 흑을 밝힌다.
- 본문은 “이 국면에서”처럼 쓰고, 번호가 필요한 캡션과 참조는 기존 책의 ‘도해 6’ 형식을 따른다. 편집자가 붙인 제목·번호·해설은 소개나 역주에서 출처를 구분한다.
- 기존 한국어판의 인명 표기를 검색해 따른다. 옛 책의 오기나 현대 분석과의 차이는 저자 문장을 보존하고 역주에 근거를 쓴다. 새로 보충한 응수는 원서 수순과 구분한다.

| 영어 | 독일어 | 한국어 |
|---|---|---|
| king, queen | König, Dame | 킹, 퀸 |
| rook, bishop, knight | Turm, Läufer, Springer | 룩, 비숍, 나이트 |
| pawn, passed pawn | Bauer, Freibauer | 폰, 통과폰 |
| opposition | Opposition | 오포지션 |
| check, mate, stalemate | Schach, Matt, Patt | 체크, 메이트, 스테일메이트 |
| perpetual check | Dauerschach | 연속 체크 또는 기존 책의 퍼페추얼 체크 |
| promotion | Umwandlung | 승격 |
| file, rank, diagonal | Linie, Reihe, Diagonale | 파일, 줄, 대각선 |
| rook pawn, bishop pawn | Turmbauer, Läuferbauer | 룩 폰(a·h), 비숍 폰(c·f) |
| variation, position | Variante, Stellung | 변형 수순, 국면 |

## 옛 기보 판독

1. 백·흑 표지를 먼저 보고 백을 아래에 놓는다. 흑이 아래인 인쇄판은 180도 돌린다. FEN은 a8에서 h1 순이다. 차례와 실제 수 번호를 확인하고 캐슬링·앙파상 권리는 앞 수순을 근거로 정한다.
2. 영문 기술식의 QR, QKt, QB, Q, K, KB, KKt, KR은 차례대로 a~h다. 각자 자기 진영에서 줄을 센다. 흑의 P–K4는 e5다. Kt는 나이트, sq는 첫째 줄이다. 독일어 기물 약자 K D T L S는 K Q R B N으로 옮긴다. 판본의 범례가 우선이다.
3. K–Kt2처럼 양쪽 파일이 가능하거나 R×P처럼 목적지가 생략되면 후보를 현재 국면과 후속 수, 체크 표시, 다음 도해에 대조한다. 합법이라는 사실만으로 원문의 의도가 확정되지는 않는다. 불명확하면 원문 표기를 역주에 남기고 확정된 수까지만 연결한다.

## 기보 만들기

`book.toml`의 출력 파일이 endgames.html이면 대응 파일은 lines/endgames.json이다. 다음은 도구 연습용 예다. 출력물을 실제 책에 추가하지 않는다.

```sh
python3 .agents/skills/chess-translate/scripts/line.py books/endgames/lines/endgames.json \
  --title '승격 예시' --fen '8/4P3/8/8/8/8/8/K6k w - - 0 1' --moves 'e8=Q!'
python3 .agents/skills/chess-translate/scripts/line.py books/endgames/lines/endgames.json \
  --title '다른 흑 응수' --branch 1.1 --moves Kd6
```

- 한 수씩 번호 없이 입력한다. 체크와 메이트 기호까지 표준 SAN으로 쓰고 !와 ?가 붙은 수는 셸에서 따옴표로 감싼다. 첫 줄 JSON에서 새 키와 값만 기존 객체에 병합하고 둘째 줄 링크를 원고에 넣는다. 기존 파일을 바꾸지 않으므로 다음 호출 전에 저장해야 번호가 겹치지 않는다.
- `f`는 전체 FEN, `n`은 시작 전까지 둔 반수, `s`와 `m`은 SAN과 UCI, `t`는 제목이다. `--branch 1.1`은 1번 기보에서 한 수를 둔 직후이며 `u`는 복귀할 부모 번호와 그 지점이다. 본선과 변형의 시작 국면을 혼동하지 않는다.
- `::: board #g번호 line=기보번호.0` 다음 줄에 `fen: 기물배치`를 쓰고 캡션과 닫는 `:::`를 붙인다. 중간 국면은 해당 반수 인덱스와 그때의 배치를 쓴다. 도해 번호, 본문 id, 기보 키는 서로 독립적이다. 여러 출력 파일로 나뉜 책은 출력별로 키를 확인한다.
