# 라스커 영문 스캔 10쪽 웹북 변환 실험

[웹북 열기](https://yominx.github.io/chess-webbook/pages/lasker-en-sample.html#p33) · [인쇄 33쪽](https://archive.org/details/bwb_S0-CIH-670/page/n62/mode/1up) · [38쪽](https://archive.org/details/bwb_S0-CIH-670/page/n67/mode/1up) · [42쪽](https://archive.org/details/bwb_S0-CIH-670/page/n71/mode/1up)

Emanuel Lasker, *Lasker’s Manual of Chess* (E. P. Dutton, New York, 1927). 저자가 직접 쓴 영문판으로 미국과 한국에서 보호 기간이 끝났다. 인쇄 33–42쪽은 PDF 63–72쪽에 해당한다. 기존 책과 별개로 저장하며 한국어 번역과 체스 이론 검토는 범위에서 제외했다.

## 수행 결과

| 대상 | 자동 처리 | 편집 및 대조 |
|---|---|---|
| 본문 | PDF를 145 dpi로 렌더링하고 Tesseract 영어 OCR을 실행 | 10쪽을 읽으며 단 순서, 문단, 줄 끝 하이픈, 강조, 쪽 경계와 기보를 정리해 excerpt.md에 저장 |
| 체스판 | 테두리 18개 탐지. 이 구간의 표본 칸을 직접 지정해 같은 활자의 기물을 분류 | 기존 웹북과 처음부터 일치한 판은 11개. 7개 판의 8칸을 스캔으로 보정해 18개 모두 일치 |
| 기보 | 입력한 SAN에서 UCI와 재생 국면 생성 | 수순과 차례, 변형의 갈림길, 본문 링크 70개를 직접 지정 |
| 화면 | 기존 웹북 빌더와 뷰어 사용 | Chromium 375px와 1280px에서 쪽 이동, 팝업, 변형과 본선 복귀 확인 |

1,152칸 중 1,144칸이 보정 전에 일치했다. 빈칸과 직접 라벨을 붙인 표본도 포함한다. 같은 스캔에서 인식 기준을 조정했으므로 새 책에 대한 정확도로 해석할 수 없다. 46번 a5, 47번 d6·f8, 49번 h6은 빈칸을 흑 퀸으로 읽었다. 50번 a1과 56번 h6의 백 룩, 51번 c3과 59번 h4의 백 퀸을 놓쳤다. 원시 배치는 detected.json, 보정은 render.py의 FIXES에 있다.

OCR과 편집본의 영숫자 토큰은 각각 2,365개와 2,279개다. 쪽별로 순서를 맞춰 2,165개가 일치했다. 머리글과 줄바꿈을 정리하고 편집본의 제목과 링크 문법을 뺀 결과다. 기술식 기보를 현대식으로 바꾼 차이도 포함하므로 OCR 오류율로 쓰지 않는다.

## 편집 결정

- 33쪽은 절 중간이므로 탐색용 제목을 붙였다. 도해 번호는 기존 웹북과 맞췄다. 44번의 Ne7+는 원문이 독자에게 불법인 이유를 묻는 수여서 재생하지 않는다.
- 42쪽에 인쇄된 흑의 R—QR7은 g2에서 a2로 가는 Ra2로 읽었다. 기존 한국어판의 Rd2와 다르며 샘플에만 반영했다. 59번은 같은 배치에서 양쪽 차례를 각각 재생할 수 있다.
- scan.py의 판 크기, 두 단의 경계, 기물 표본은 이 판본에 맞췄다. 새 PDF에는 재조정이 필요하다. OCR에서 편집본으로 넘어가는 단계와 기보 판독은 수작업이다.

## 재현 방법

저장소 루트에서 실행한다. Python 3.12, Tesseract 5.5.0과 eng 언어 데이터를 사용했다. 편집본만 빌드할 때는 chess와 마지막 명령만 필요하다.

```sh
python3 -m pip install chess==2.1.0 pymupdf==2.3 opencv-python-headless==5.1.0.95
curl -fL https://archive.org/download/bwb_S0-CIH-670/bwb_S0-CIH-670.pdf -o /tmp/lasker.pdf
python3 experiments/lasker-en/scan.py /tmp/lasker.pdf /tmp/lasker-ocr
python3 experiments/lasker-en/compare.py /tmp/lasker-ocr
python3 experiments/lasker-en/render.py
```

마지막 명령은 저장된 detected.json과 excerpt.md를 사용해 pages/lasker-en-sample.html을 다시 만든다. 기본 빌드 목록과 메인 서재에는 넣지 않았다.
