# DITM Lab 홈페이지 관리 안내

국문과 영문 홈페이지는 같은 원고와 데이터를 사용합니다. GitHub에서 기본 브랜치에 변경 내용을 커밋하면 Actions에서 사진과 소식을 처리하고 사이트를 검사한 뒤 배포합니다. 검사에 실패하면 이전에 배포한 사이트가 유지됩니다. 생성된 `_site/`는 편집하거나 커밋할 필요가 없습니다.

| 할 일 | 편집할 파일 | 함께 갱신되는 곳 |
|---|---|---|
| 연구실 이전, 연락처 수정 | [location.yml](_data/location.yml) | 한영 연락처, 하단 주소, 구성원·교수 소개, 문의 링크 |
| 사진첩 추가 | [gallery.yml](_data/gallery.yml)과 [원본 폴더](assets/media/) | 한영 사진첩, 가로·세로 크기, 목록용 WebP |
| 논문 추가 | [publications.yml](_data/publications.yml) | 논문 목록과 분류별 편수, 참여 학생의 실적, 교수 소개의 대표 논문 |
| 학회 발표 등 | [student_works.yml](_data/student_works.yml) | 참여 학생별 연구 실적 |
| 국문·영문 소식 등록 | [_news/](_news/)의 글 한 개 | 언어별 상세, 목록, 홈, 이전·다음 글, 언어 전환 |
| 구성원 추가·졸업 | [members.yml](_data/members.yml) | 양쪽 구성원 페이지와 성과 연결 |
| 교수 소개와 연구실 소개 | [pi.yml](_data/pi.yml), [research.yml](_data/research.yml) | 교수 소개, 홈의 질문과 소개의 연구 사례 |
| 홈 제목과 메뉴 | `index.html`와 `en/index.html`의 description, [navigation.yml](_data/navigation.yml) | 첫 화면, 상단 메뉴 |

## 1. 주소나 호실이 바뀔 때

`_data/location.yml`에는 학생 연구실 `student_room: "B119-2"`와 교수 연구실 `faculty_room: "421"`이 구분됩니다. 한 곳만 이동하면 해당 값 하나만 고칩니다. ‘호’와 ‘Room’은 화면에 자동으로 붙습니다. 다른 건물로 옮기면 같은 파일의 `ko`와 `en` 안에 있는 건물명과 주소도 함께 고칩니다.

- 우편번호는 앞자리 0이 유지되도록 따옴표에 넣습니다. 전화번호는 지역번호부터 하이픈을 포함해 씁니다. 영문 국제번호와 전화 링크는 자동으로 만들어집니다.
- 이메일 한 곳을 바꾸면 메일 링크도 변경됩니다. 카카오맵은 국문 대학명과 건물명으로 검색합니다. 검색어가 맞지 않으면 `map_query`를 지정합니다. 영문 Contact의 Google Maps는 `_data/location.yml`의 `google_maps_url`에 있는 새천년관 핀으로 연결됩니다. 건물이 바뀌면 이 URL도 갱신합니다.
- 이전 행사 기록의 장소나 사진 속 글씨는 그대로 남습니다.

## 2. 사진을 추가할 때

JPG·JPEG, PNG, WebP 정지 사진을 `assets/media/`에 넣습니다. 띄어쓰기 대신 하이픈이나 밑줄을 씁니다. 기존 파일을 덮어쓰지 않도록 새 이름을 정합니다. 같은 사진은 사진첩과 소식에서 같은 파일명을 사용하세요.

사진첩에 추가하려면 `_data/gallery.yml`에 아래 형식으로 한 항목을 적습니다. 다음은 입력 예시입니다.

```yaml
- title: "연구실 세미나"
  title_en: "Lab seminar"
  date: "2026-09-10"
  image: "/assets/media/seminar-20260910.jpg"
```

소식에만 넣을 사진은 사진첩에 등록하지 않아도 됩니다. 소식의 대표 사진은 상단 공통 항목에 `preview_image: seminar-20260910.jpg`를 넣고, 각 언어의 `preview_image_alt`에 사진 설명을 적습니다. 본문에 넣을 때는 아래와 같이 쓰고 영문 본문에서는 alt를 영어로 작성합니다.

```liquid
{% include news-photo.html file="seminar-20260910.jpg" alt="세미나에서 발표하는 모습" %}
```

빌드 시 등록된 사진의 회전 정보와 가로·세로를 읽고, 비율을 유지해 가로 540px·세로 960px 이내의 WebP를 만듭니다. 작은 원본은 확대하지 않습니다. 여러 곳에서 같은 사진을 사용해도 축소본은 하나만 만듭니다. 브라우저는 표시 크기와 화면 해상도에 따라 적절한 이미지를 선택합니다. 확대할 때는 원본을 엽니다. 원본도 공개되므로 게시할 수 있는 사진만 준비하고 필요한 경우 위치 정보 등은 미리 제거하세요.

### 인물 사진

원본 한 장을 `assets/media/`에 추가한 뒤 `_data/members.yml`이나 `_data/pi.yml`에서 해당 인물의 `photo`에 `/assets/media/파일명.jpg`를 적습니다. 학생 사진이 없으면 photo를 생략할 수 있습니다. 빌드할 때 원본 방향과 비율을 유지한 WebP를 학생은 최대 336px, 교수는 최대 752px 너비로 만듭니다. 화면 폭과 화소 밀도에 따라 브라우저가 크기를 선택합니다. 작은 원본은 확대하지 않습니다. `assets/thumbs/`에는 파일을 직접 올리지 않습니다.

## 3. 논문을 학생 실적에 연결할 때

`_data/publications.yml`에서 비슷한 논문을 복사해 제목, 저자, 학술지, 연도와 링크를 바꿉니다. 아래 줄을 그 논문의 다른 필드와 같은 깊이에 추가합니다. `members.yml`에서 각 학생의 고유한 `id`를 가져옵니다.

```yaml
  students: ["sim-haewon", "kim-soobin"]
```

이렇게 하면 논문은 ‘학생 참여’에 한 편으로 집계되고 두 학생의 실적에 각각 한 번씩 나옵니다. 한 명이면 ID 한 개만 적습니다. 참여 학생이 없는 논문은 이 줄을 뺍니다. 저자 이름의 표기나 순서로 참여자를 추정하지 않습니다. 저자와 교신저자 기호(*)는 실제 논문대로 따로 확인해 적습니다.

- 대표 논문은 `featured: true`를 넣습니다. 기존 `student_involved`와 구성원별 `achievements`는 자동 생성됩니다. 직접 입력하면 검사가 중단됩니다.
- 영문 논문 페이지는 `title_en`, `authors_en`, `venue_en`을 우선 표시합니다. 각 항목이 없으면 원래 값을 사용합니다. 영문 저자명에도 교신저자 뒤에 별표를 붙입니다. 공식 영문 제목은 발행처나 DBpia에서 확인해 입력합니다. 자동 번역을 사용하지 않습니다.
- `url`에 DOI 주소를 적으면 구성원별 연구 성과의 제목도 같은 논문에 연결됩니다. 주소가 없는 발표는 일반 텍스트로 표시합니다. 필요하면 `indexes: [KCI]`, `award`, `award_en`을 추가합니다. 연도는 따옴표 없이 네 자리 숫자로 씁니다.
- 학술지 논문 목록에 없는 학회 발표는 `_data/student_works.yml`에 한 번만 넣고 동일하게 `students`를 지정합니다.
- 학생이 졸업하면 기존 ID를 그대로 유지한 채 `alumni`로 옮기고 직함을 고칩니다. `role`은 필수이며 영문으로 적습니다(예: `"MS, 2026"`). 국문 페이지에 다르게 표시할 때만 `role_ko`를 추가합니다(예: `"석사 졸업 · 2026"`). 중복 ID와 등록되지 않은 ID, 같은 논문을 중복 등록한 경우에는 오류 메시지를 확인합니다.
- 관련 소식이 있으면 `related_news`에 해당 국문 상세 글의 주소 경로를 적습니다. 영문 사이트에는 짝이 되는 영문 글이 연결됩니다. 연구실 소개의 사례 논문은 `research.yml`과 `publications.yml`의 URL을 일치시킵니다.

## 4. 한영 소식을 작성할 때

```sh
python3 _tools/new_post.py event spring-seminar
```

`_news/YYYY-MM-DD-spring-seminar.md` 파일 한 개가 만들어집니다. 기본값은 한국 시간 오늘이며, 다른 날짜는 명령 뒤에 `--date YYYY-MM-DD`를 붙입니다. 분류는 `event` 행사, `award` 수상, `grant` 연구비, `people` 구성원, `research` 연구, `notice` 공지입니다. 탭과 홈 분류는 [news_categories.yml](_data/news_categories.yml)에서 정합니다.

1. 날짜는 파일명에 쓰고 분류는 공통으로 한 번만 적습니다. `ko`와 `en` 안에 각 언어의 제목과 요약을 작성합니다. 목록에 따로 쓸 짧은 제목은 `home_title`입니다.
2. 본문은 위쪽에 국문을 쓰고 `<!-- en -->` 한 줄 다음에 영문을 씁니다. 직접 번역문을 작성해야 합니다. [기존 소식 예시](_news/2026-09-01-welcome-new-members.md)를 참고하세요.
3. 게시 준비가 끝나면 `published: false` 한 줄을 지웁니다. 미래 날짜의 글은 그 날짜 이후 처음 다시 빌드할 때 나옵니다. 자동 예약 실행은 설정되어 있지 않습니다. 공개 저장소에 올린 초안이나 사진은 소스에서 열람할 수 있습니다.
4. 새 글의 언어별 주소는 파일명에서 자동 생성됩니다. 기존 글의 `permalink`는 공유된 주소를 유지하기 위해 남겨 둡니다. 예전 글을 복사해 새 글을 쓰는 경우 기존 `permalink` 두 줄을 지웁니다. 예전 방식의 `_posts/`와 `en/news/`에 소식 파일을 따로 추가하지 마세요.
5. 홈에는 연구 소식(`group: research`)과 연구실 소식(`group: life`)이 최신순으로 두 건씩 자동으로 나옵니다. 좁은 화면은 네 건을 날짜순으로 보여 줍니다. 1100px 이상에서는 대표 사진이 있는 가장 최근 연구 소식이 왼쪽에 크게 놓입니다. 이 너비를 바꿀 때는 `site.css`의 `.opus-list`와 `site.js`의 `.opus-lead` 부분을 함께 고칩니다.

## 로컬 미리보기와 검사

Ruby와 Bundler, Python 3.12 환경을 권장합니다. 처음 한 번 이 폴더에서 실행합니다.

```sh
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
bundle install
python3 _tools/manage.py check
python3 _tools/manage.py serve
```

터미널을 다시 열면 `source .venv/bin/activate`로 환경을 활성화합니다.

| 명령 | 결과 |
|---|---|
| `python3 _tools/manage.py check` | 임시 폴더에서 운영 빌드를 만들고 검사합니다. 기존 미리보기는 유지됩니다. |
| `python3 _tools/manage.py serve` | 한 번 빌드하고 http://127.0.0.1:4000/ 에서 미리 봅니다. 다른 포트는 `--port 4001`처럼 지정합니다. |
| `python3 _tools/manage.py preview` | 서버가 켜진 동안 다른 터미널에서 변경 내용을 재생성합니다. 브라우저를 새로고침하세요. |
| `python3 _tools/manage.py build` | 운영 결과를 검사한 뒤 성공한 경우에만 `_site/`를 교체합니다. |

주소 중복, 언어별 연결, 누락된 사진, 학생 ID, 논문 분류와 내부 링크 등을 검사합니다. 외부 학술지·지도 연결의 실제 응답과 번역 품질은 확인 대상에서 제외됩니다. 기본 Jekyll 명령만 실행하면 원고 변환 단계를 건너뜁니다. 이 B안은 위 명령을 사용하세요.

## 운영 전환 시 한 번 확인할 사항

- 기존 운영 파일과 새 원고를 비교해 추가된 소식·사진·논문을 먼저 옮깁니다. 예전 소식 파일이나 중복 배포 작업이 남지 않도록 별도 브랜치에서 확인합니다. 운영 도메인용 `CNAME`을 다른 저장소에 적용하지 마세요.
- [GitHub Pages 설정](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)에서 **Settings → Pages → Build and deployment → Source → GitHub Actions**를 선택합니다. [pages.yml](.github/workflows/pages.yml)이 Python으로 준비한 내용을 Jekyll로 빌드합니다. 브랜치 푸시와 PR은 검사를 실행하며, 기본 브랜치에 푸시하거나 해당 브랜치에서 수동 실행하면 검사를 통과한 결과가 배포됩니다. 저장소의 Actions 권한과 Pages 배포 환경 제한도 확인하세요.
- 로컬 푸시 직전 검사까지 원하면 기존 Git 훅 설정을 확인한 뒤 새 B안 저장소에서 `git config --local core.hooksPath .githooks`로 켭니다. `.githooks/pre-push`는 실행 권한이 있어야 합니다. 각 작업자가 따로 설정합니다. 웹에서 편집할 때는 GitHub Actions가 커밋 후에 검사합니다.
- GA4는 `_config.yml`의 `G-P2NSK1LZBW`와 `_includes/analytics.html`에서 관리합니다. 운영용 빌드에서 페이지별 태그 하나를 검사합니다. HTTPS 운영 도메인에서만 로드하며 개발용 미리보기는 태그를 제외합니다. 배포한 다음 GA4 실시간 보고서에서 수신 여부를 확인하세요.
