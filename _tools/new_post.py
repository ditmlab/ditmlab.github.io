"""Create a single bilingual Markdown draft, without changing the built site."""
from argparse import ArgumentParser
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import re

root = Path(__file__).resolve().parents[1]
categories = re.findall(r"^([a-z][a-z0-9_-]*):", (root / "_data/news_categories.yml").read_text(encoding="utf-8"), re.M)
parser = ArgumentParser(description=__doc__)
parser.add_argument("category", choices=categories)
parser.add_argument("slug", help="e.g. spring-seminar")
parser.add_argument("--date", type=date.fromisoformat, default=datetime.now(timezone(timedelta(hours=9))).date())
args = parser.parse_args()
if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", args.slug):
    parser.error("영문 소문자, 숫자와 단어 사이의 하이픈만 사용하세요.")
path = root / "_news" / f"{args.date.isoformat()}-{args.slug}.md"
path.parent.mkdir(exist_ok=True)
if path.exists():
    parser.error(f"이미 있는 소식입니다. {path.name}")

draft = f'''---
news_category: {args.category}
published: false
# preview_image: example.jpg
ko:
  title: ""
  summary: ""
  # preview_image_alt: "사진 설명"
en:
  title: ""
  summary: ""
  # preview_image_alt: "Photo description"
---

<!-- 한국어 본문을 여기에 작성하세요. -->

<!-- en -->

<!-- Write the English text here. -->
'''
with path.open("x", encoding="utf-8") as out:
    out.write(draft)
print(path.relative_to(root))
print("두 언어의 제목, 요약, 본문을 작성하세요. 본문 사이의 <!-- en --> 줄은 유지하고 공개할 때 published: false 줄을 지웁니다.")
