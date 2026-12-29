# 체스 고전 웹북

체스 고전을 한국어로 읽는 웹북입니다. 본문의 수를 누르면 체스판이 열립니다.
<https://yominx.github.io/chess-webbook/>

## 로그인 서버 실행

홈은 Django 템플릿이며 책은 로그인 없이도 읽을 수 있습니다. Google, 네이버, 카카오 계정으로만 로그인합니다. 서버에는 자체 회원 테이블이 없고, 공급자의 아이디·이메일·비밀번호·토큰을 보관하지 않습니다. 로그인 후 세션에 공급자 이름과 공급자별로 가명 처리한 식별자를 최대 14일간 저장합니다. 서로 다른 공급자의 계정은 자동으로 연결되지 않습니다. 로그아웃하면 웹북 세션이 종료됩니다. 읽던 쪽과 설정은 공용 기기에서도 브라우저에 남습니다.

저장소 루트에서 Python 3.11 이상으로 실행합니다.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r server/requirements.txt
export WEBBOOK_DEV=1
python -m server migrate
python -m server test server
python -m server runserver 127.0.0.1:8000
```

### 소셜 로그인 설정

각 개발자 콘솔에서 웹 애플리케이션을 만들고 아래 콜백을 등록합니다. 표의 경로 앞에 실제 접속할 출처를 붙입니다. 예를 들어 로컬 Google 콜백은 `http://127.0.0.1:8000/login/google/callback/`입니다. 호스트와 포트, 마지막 슬래시까지 일치해야 합니다. 공급자가 HTTPS를 요구하면 등록된 HTTPS 도메인을 사용합니다.

| 공급자 | 서버 환경 변수 | 콜백 경로 |
| --- | --- | --- |
| [Google](https://console.cloud.google.com/auth/clients) | `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | `/login/google/callback/` |
| [네이버](https://developers.naver.com/apps/) | `NAVER_CLIENT_ID`, `NAVER_CLIENT_SECRET` | `/login/naver/callback/` |
| [카카오](https://developers.kakao.com/console/app) | `KAKAO_CLIENT_ID` (REST API 키), `KAKAO_CLIENT_SECRET` | `/login/kakao/callback/` |

카카오는 카카오 로그인과 Client Secret을 활성화합니다. 네이버와 카카오에서 이메일·이름 등 추가 동의 항목은 설정하지 않습니다. Google은 openid 권한만 요청합니다. 환경 변수는 프로세스 실행 전에 주입합니다. 키가 없는 공급자는 준비 중으로 표시됩니다. 앱 비밀키는 저장소에 올리지 않습니다. 프록시와 로그 수집기에서 콜백 URL의 쿼리 문자열은 기록하지 않도록 설정합니다.

이전 자체 로그인 버전을 사용했다면 새 세션 DB로 시작하세요. 기존 DB의 계정 데이터는 자동으로 삭제되거나 이전되지 않습니다.

### 운영 배포

- `WEBBOOK_DEV`를 해제하고 `WEBBOOK_HOST`에 도메인 하나를 지정합니다. `WEBBOOK_SECRET_KEY`는 `python -c 'import secrets; print(secrets.token_urlsafe(64))'` 로 한 번 생성해 서버 비밀 저장소에 보관합니다.
- `WEBBOOK_DB`에 배포 폴더 밖의 영구 SQLite 파일 경로를 지정합니다. 기본값은 저장소 루트의 `webbook-sessions.sqlite3`입니다. 서비스 계정만 접근할 수 있도록 디렉터리 권한을 제한하고 백업합니다.
- HTTPS 전용으로 서비스합니다. 신뢰할 수 있는 프록시가 외부의 `X-Forwarded-Proto`를 덮어쓰고 백엔드로의 직접 접속을 차단한 경우에만 `WEBBOOK_TRUST_PROXY=1`을 설정합니다. 프록시에서 로그인 요청 빈도를 제한합니다. 저장소 전체를 정적 경로로 공개하지 마세요.
- 운영 환경 변수를 적용한 후 아래 명령을 실행합니다. 만료된 세션은 `python -m server clearsessions` 로 매일 정리합니다.

```sh
python -m server check --deploy
python -m server migrate
gunicorn server.wsgi:application --bind 127.0.0.1:8000 --no-control-socket
```

## 체스 고전 번역 이어가기

Codex에서 `$chess-translate 베르거 제3부(152쪽)부터 순서대로 번역해 줘`처럼 요청합니다. 다른 에이전트는 [번역 스킬](.agents/skills/chess-translate/SKILL.md)을 열고 같은 절차를 따르면 됩니다.

[문체·기보 안내](.agents/skills/chess-translate/references/style.md)에 용어집과 기보 생성 예시가 있습니다. 책별로 [인계 양식](.agents/skills/chess-translate/references/progress.md)을 복사해 [베르거 진행 기록](books/endgames/progress.md)처럼 미수록 구간과 검사 결과를 남깁니다.

## 고치는 방법

1. `books/책이름/chapters/` 의 Markdown 파일을 고칩니다.
2. `python build.py` 를 실행합니다. Python 3.11 이상이면 되고, 따로 설치할 것은 없습니다.
3. 고친 원고와 새로 생성된 HTML을 함께 올립니다.

`pages/` 아래 HTML은 생성된 파일입니다. 직접 고치면 다음 생성 때 사라집니다. `index.html` 은 생성 대상이 아니므로 직접 고칩니다.

| 위치 | 내용 |
|---|---|
| `books/책이름/book.toml` | 제목, 설명, 출력 파일, 장 순서 |
| `books/책이름/chapters/*.md` | 본문 |
| `books/책이름/original/*.md` | 원문. 번역의 기준이며 고쳐 쓰지 않습니다 |
| `books/책이름/lines/*.json` | 체스판에서 재생할 기보 |
| `books/책이름/outline.json` | ☰ 목차. 제목을 바꾸면 여기도 고칩니다 |
| `books/책이름/about.md` | 책 소개와 평가. `about-책이름.html` 이 됩니다 |
| `books/책이름/extra.css` | 그 책에만 쓰는 모양(없어도 됨) |
| `viewer/` | 모든 책이 함께 쓰는 화면과 체스판 |
| `assets/` | 목록 아이콘과 공유 이미지 |

장 제목은 본문 제목, 장 파일의 `title`, `outline.json` 에 각각 있습니다. 『나의 시스템』은 `01-contents.md` 에도 있습니다.

## 검사

```bash
python build.py --check
```

원고와 HTML이 일치하는지 봅니다. 끊어진 링크, 중복된 id, 없는 기보는 생성할 때 항상 검사합니다.

```bash
pip install chess
```

```bash
python tools/check_moves.py
```

모든 기보가 규칙에 맞는지, 도해가 기보의 국면과 같은지 봅니다.

## 원고 문법

문단과 제목은 빈 줄로 나눕니다.

| 쓰기 | 뜻 |
|---|---|
| `## 제목`, `### 제목` | 큰 제목, 작은 제목 |
| `*기울임*`, `**굵게**` | 강조 |
| `[2.exd5](m:5.1)` | 5번 기보의 1번째 수. 누르면 체스판이 열립니다 |
| `[도해 4](#g3)` | id 가 `g3` 인 곳으로 가는 링크 |
| `[[page 21]]` | 여기부터 원서 21쪽(한 줄을 차지) |
| `[[p20]]` | 문장 중간에서 20쪽이 시작됨 |
| `[^12-1]` | 12쪽의 1번 각주 |
| 문단 끝 `{#t195 .sm}` | 문단의 id 와 모양. `.m`·`.mvl` 수순, `.sm` 작은 글씨, `.note` 설명, `p=20` 원서 쪽(자동 계산과 다를 때만). 새 문단에는 생략해도 됩니다 |

id 는 목차와 링크가 가리키는 이름이므로 이미 있는 것은 바꾸지 않습니다. 본문에 `*` 를 글자 그대로 쓰려면 `&#42;` 로 적습니다. 표에 없는 모양은 HTML을 그대로 써도 됩니다.

도해. `line` 은 눌렀을 때 열 기보, `fen` 은 그림의 국면입니다.

```text
::: board #g3 line=5.0
fen: rnbqkbnr/ppp1pppp/8/3p4/4P3/8/PPPP1PPP/RNBQKBNR
**도해 4** 백 차례.
:::
```

기보표. 한 줄이 `번호 | 백 | 흑` 입니다.

```text
::: moves
1. | | [a5](m:38.2)
2. | [a4](m:39.1) | [Kf6](m:39.2)
:::
```

각주.

```text
::: notes
[^12-1]: 역주. 내용
:::
```

기보 파일(`lines/*.json`)의 한 항목. `f` 는 시작 국면(FEN), `s` 는 표시할 수, `m` 은 같은 수의 출발·도착 칸, `n` 은 첫 수의 순번(백의 1수면 0, 흑의 1수면 1, 백의 2수면 2), `t` 는 체스판 위 제목입니다. 새 기보는 기존 항목을 복사해 새 번호로 만드는 것이 쉽습니다.

## 원문 출처

`book.toml` 의 `[source]` 에 적은 내용이 모든 장의 끝과 책 소개에 표시됩니다. 원문 스캔이 있으면 `page_link` 로 그 장이 시작하는 쪽을 바로 엽니다. `[source]` 가 없으면 생성되지 않습니다. 장마다 대본이 다르면 그 장의 머리 정보에 `[source]` 를 적습니다.

## 원문 보관

책마다 원서의 글을 `original/` 에 따로 둡니다. 번역은 어느 언어든 이 원문에서 옮깁니다. 다른 번역본을 다시 옮기지 않습니다.

- 파일 이름, 도해 id, 쪽 표시는 `chapters/` 와 같게 합니다.
- 철자와 기보 표기를 원서 그대로 둡니다. 원서의 오식도 고치지 않고 `notes.csv` 에 적습니다. 옮길 때 생긴 판독 오류만 스캔을 보고 고칩니다.
- 역주와 기보 링크는 넣지 않습니다. 출처와 확인한 범위는 `original/README.md` 에 적습니다.
- 이용 조건이 붙은 전사본은 넣지 않습니다.

```bash
python tools/check_original.py
```

원문과 번역 원고의 장, 도해, 쪽 표시가 같은지 봅니다.

| 책 | 원문 상태 |
|---|---|
| 체스의 기초 | 교정 마침 |
| 라스커의 체스 교본 | 95–374쪽 교정 마침. 두 서문과 1–94쪽은 교정 전 |
| 나의 시스템, 체스의 상식, 체스의 미들게임, 나의 체스 인생, 체스의 기술: 엔드게임 편, 체스의 기술: 미들게임 편 | 교정 전 |
| 엔드게임의 이론과 실제 | 독일어. 1–151쪽(제2부까지)은 장별 파일로 교정 전. 그 뒤 416쪽까지는 `ocr.txt` 에만 있음 |

교정 전 원문도 장별 파일로 나누어 사이트의 `원문` 에서 읽을 수 있습니다. 머리 정보에 `ocr = true` 를 적으면 장 첫머리에 교정 전이라는 안내가 붙습니다. 스캔과 대조해 교정을 마친 장에서는 이 줄을 지웁니다. `ocr.txt` 는 손대지 않은 인식 결과이며 사이트에는 쓰지 않습니다.

## 새 책 추가

`books/` 의 기존 책 폴더를 본떠 `book.toml` 을 만듭니다. `key` 와 `file` 은 다른 책과 겹치지 않게 정합니다. 기보가 많은 책은 초고를 텍스트로 쓰고 다음 도구로 바꾸면, 모든 수를 두어 보며 검사하고 기보 파일과 목차까지 만들어 줍니다. 초고 문법은 `tools/import_book.py` 맨 위에 있습니다.

```bash
python tools/import_book.py books/책이름 초고.txt
```

이 도구를 다시 실행하면 그 책의 `chapters/`, `lines/`, `outline.json` 을 덮어씁니다. 그 뒤로 Markdown을 직접 고쳤다면 초고로 돌아가지 마세요. 마지막으로 `python build.py` 를 실행하고 `index.html` 에 책 카드를 추가합니다. 카드의 `data-tags` 에 주제 태그를 적고 위쪽 태그 버튼의 권수도 고칩니다. 원고 분량이 바뀌면 `python tools/reading_time.py` 로 카드의 분량과 예상 시간을 다시 넣습니다.

책을 고를 때 확인한 저작권 상태와 순서는 `CATALOG.md` 에 있습니다.

## 라이선스 표시

체스 기물 도형은 Colin M.L. Burnett (Cburnett)의 작품이며 BSD 라이선스로 씁니다. 전문은 `LICENSES/chess-pieces-BSD.txt` 에 있습니다.
