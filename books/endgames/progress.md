# 베르거 『엔드게임의 이론과 실제』 번역 진행 기록

- 요한 베르거(1845–1933), 1890년 라이프치히 Veit & Comp. 독일어 초판, 본문 416쪽.
- [표제지](https://books.google.com/books?id=h1tAAAAAYAAJ&pg=PP11) · [하버드대 소장본](https://babel.hathitrust.org/cgi/pt?id=hvd.hn51ya) · [HathiTrust 권리 기록](https://catalog.hathitrust.org/api/volumes/full/oclc/4524921.json)에서 hvd.hn51ya는 pd로 분류된다.
- 책의 원문 링크는 인쇄 쪽 N에 Google Books PA{N}을 사용한다. 새 구간의 시작과 끝에서 인쇄 쪽을 대조한다.

| 인쇄 쪽 | 장 파일 | 번역 | 원문 대조 | 기보 검사 | 엔진 검사 |
|---|---|---|---|---|---|
| 1–6 | 00-intro.md | 서론 일부 발췌 | 기존 소개에 소장본 대조 명시 | 통과 | 별도 기록 없음 |
| 7–8 | — | 미수록 | 내용 확인 필요 | — | — |
| 9–13 | 01-queen.md, 02-rook.md | 제1부 개관 및 §1–2 발췌 | 기존 소개에 소장본 대조 명시 | 통과 | 별도 기록 없음 |
| 14–416 | — | 미수록 | §3 시작 위치 확인 필요 | — | — |

## 다음 작업

1. 순서대로 완역할 때는 00-intro.md 끝을 [6쪽](https://books.google.com/books?id=h1tAAAAAYAAJ&pg=PA6)과 먼저 대조한다. [7쪽](https://books.google.com/books?id=h1tAAAAAYAAJ&pg=PA7)과 8쪽에서 본문과 빈 면을 구별하고 앞 구간의 빠진 문단까지 확인한다.
2. 제1부를 먼저 이어갈 때는 [13쪽](https://books.google.com/books?id=h1tAAAAAYAAJ&pg=PA13)의 룩 절 끝과 [14쪽](https://books.google.com/books?id=h1tAAAAAYAAJ&pg=PA14)을 확인한다. 서론은 로마 숫자 introI–introVII, 제1부는 g1–g4를 쓴다.
3. 현재 마지막 그림 g4는 기보 6에 연결된다. lines/endgames.json에는 1–45번이 있으므로 추가 직전에 다시 확인한다. 원서에서 생략한 상대 응수를 예시로 보충할 때는 그 사실을 표시한다.

기존 발췌본은 build.py --check와 tools/check_moves.py를 통과했다. 이번 기록 작성 때 원문 재대조와 화면 검사는 하지 않았다.
