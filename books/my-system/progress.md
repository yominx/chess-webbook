# 나의 시스템 · 1930년 영어판 대본 교체 기록

- 목적: 이용을 개인적·비상업적 범위로 한정한 nimzowitsch.net 전사본 대신, 보호기간이 끝난 영어판에서 문장을 새로 옮긴다.
- 새 대본: Aron Nimzowitsch, My System, trans. Philip Hereford (New York: Harcourt, Brace, 1930). https://archive.org/details/mysystemchesstre0000aron
- 이용 근거: 저자 1935년 사망. 역자 본명 Arthur Hereford Wykeham George, 1937년 사망. 한국은 1962년 이전 사망자의 보호기간이 끝났고, 미국은 1930년 이전 출판물의 보호기간이 끝났다. 법률 자문이 아니다.
- 인쇄 N쪽 = 스캔 n(N+21).
- 기보(lines), 체스판, 문단 id, 쪽 표시는 바꾸지 않는다. 영어판에 없는 문장은 옮긴 원고에 남기지 않는다.
- 장 하나를 다 옮기면 바로 chapters/에 넣고, 그 장의 머리 정보에 영어판 `[source]`를 적는다. 모두 끝나면 book.toml로 옮긴다.
- 옛 원고는 git 기록(6f4cde8)에 있다.

## 구간별 상태

| 영어판 쪽 | 장 파일 | 상태 | 보류 사유 |
|---|---|---|---|
| v–viii | 03-preface.md | 교체 | 저자 머리말은 영어판에 없어 뺌. 수상 기록의 상대 명단은 생략 |
| 1–17 | 04-part1.md, 05-part1-ch1.md | 교체 | — |
| 18–31 | 06-part1-ch2.md | 교체 | 장 끝 도식은 영어판에 없어 뺌 |
| 32– | 07-part1-ch3.md부터 | 미착수 | — |

번역은 OCR을 읽고 옮겼으며 사람 교열은 없다. 수순과 체스판은 기존 원고와 같다.

## 다음 작업

- 32쪽 제3장 The Seventh and Eighth Ranks부터.
- 영어판에 없는 부분: 둘째 저자 머리말(제8국 뒤), 추록(1911–1914년 체스 혁명, 장 20–24). 교체할 때 뺄지 정해야 한다.
- 영어판은 대국을 50판 싣는다(현재 41판). 추가 대국을 넣을지 정해야 한다.
- 교체를 마치면 book.toml [source], 표지, 일러두기, 목차, 판본과 출처, about.md, CATALOG.md를 함께 고친다.
