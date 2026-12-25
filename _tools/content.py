"""Prepare Jekyll inputs in a disposable staging tree, never in the authoring tree."""
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import re
import shlex

import yaml
from PIL import Image, ImageOps


class StrictLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        result = super().construct_mapping(node, deep=deep)
        if len(result) != len(node.value):
            raise ValueError(f"중복된 YAML 항목이 있습니다. {node.start_mark.line + 1}행 부근")
        return result


def dump(data):
    return yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=4096)


def load(text):
    return yaml.load(text, Loader=StrictLoader)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def present(value):
    return isinstance(value, str) and bool(value.strip())


def portrait(root, person, widths):
    """Write only the responsive sizes needed for the People and Professor layouts."""
    person.pop("portrait_sizes", None)
    path = person.get("photo")
    if not path or path == "/assets/media/avatar-placeholder.svg":
        return
    require(isinstance(path, str) and re.fullmatch(r"/assets/media/[\w-][\w.-]*\.(?:jpe?g|png|webp)", path, re.I),
            f"구성원 사진 경로를 확인하세요. {path}")
    image_path = root / path.lstrip("/")
    require(image_path.is_file() and not image_path.is_symlink(), f"구성원 사진이 없습니다. {path}")
    target = root / "assets/thumbs/people"
    target.mkdir(parents=True, exist_ok=True)
    variants = []
    with Image.open(image_path) as im:
        require(not getattr(im, "is_animated", False), f"구성원 사진은 정지 이미지로 지정하세요. {path}")
        source = ImageOps.exif_transpose(im)
        if source.mode not in ("RGB", "RGBA"):
            source = source.convert("RGBA" if "transparency" in source.info else "RGB")
        for width in sorted({min(x, source.width) for x in widths}):
            height = max(1, round(source.height * width / source.width))
            out = target / f"{image_path.name}-{width}.webp"
            if not out.exists():
                image = source.resize((width, height), Image.Resampling.LANCZOS)
                image.save(out, "WEBP", quality=88, method=5, icc_profile=source.info.get("icc_profile", b""))
            variants.append(dict(url="/" + out.relative_to(root).as_posix(), width=width, height=height))
    person["portrait_sizes"] = variants


class Photos:
    """One measurement and one upright thumbnail per referenced original."""
    def __init__(self, root):
        self.folder = root / "assets/media"
        self.thumbs = root / "assets/thumbs"
        self.thumbs.mkdir(parents=True, exist_ok=True)
        self.items = {}

    def get(self, name):
        require(present(name) and re.fullmatch(r"[\w-][\w.-]*\.(?:jpe?g|png|webp)", name, re.I),
                f"assets/media/에 넣은 JPG, PNG, WebP 파일명만 적으세요. 공백 대신 - 또는 _를 사용하세요. ({name})")
        if name in self.items:
            return self.items[name]
        source = self.folder / name
        require(source.is_file() and not source.is_symlink(), f"사진 없음 또는 잘못된 원본 경로 {name}")
        with Image.open(source) as image:
            require(not getattr(image, "is_animated", False), f"움직이는 이미지 대신 정지 사진을 넣으세요. {name}")
            corrected = ImageOps.exif_transpose(image)
            w, h = corrected.size
            # Cap both dimensions for portraits and panoramas. Never upscale.
            corrected.thumbnail((540, 960), Image.Resampling.LANCZOS)
            filename = name + ".webp"
            options = {"quality": 88, "method": 4}
            if corrected.info.get("icc_profile") and corrected.mode in ("RGB", "RGBA"):
                options["icc_profile"] = corrected.info["icc_profile"]
            corrected.save(self.thumbs / filename, "WEBP", **options)
            self.items[name] = dict(width=w, height=h, thumb=filename,
                                    thumb_width=corrected.width, thumb_height=corrected.height,
                                    rotated=image.getexif().get(274, 1) in (5, 6, 7, 8))
        return self.items[name]


def gallery(path, photos):
    entries = load(path.read_text(encoding="utf-8"))
    require(isinstance(entries, list), "사진첩은 목록이어야 합니다.")
    for index, item in enumerate(entries, 1):
        require(isinstance(item, dict) and all(present(item.get(key)) for key in ("title", "title_en", "image")),
                f"{index}번째 사진의 한영 제목과 경로를 확인하세요.")
        item["date"] = date.fromisoformat(str(item.get("date"))).isoformat()
        name = item["image"].removeprefix("/assets/media/")
        item.update(photos.get(name))
        item["image"] = "/assets/media/" + name
    path.write_text(dump(entries), encoding="utf-8")


def body_photos(body, photos):
    for args in re.findall(r"{%-?\s*include\s+news-photo\.html\b(.*?)-?%}", body, re.S):
        fields = dict(arg.split("=", 1) for arg in shlex.split(args))
        require(present(fields.get("alt")), "news-photo.html의 alt에 사진 설명을 적으세요.")
        photos.get(fields.get("file"))


def article(path, root, categories, seen, photos):
    match = re.fullmatch(r"(\d{4}-\d{2}-\d{2})-([a-z0-9]+(?:[-_][a-z0-9]+)*)\.md", path.name)
    require(match, "소식 파일명은 YYYY-MM-DD-slug.md 형식이어야 합니다.")
    day, slug = match.groups()
    published_on = date.fromisoformat(day)
    text = path.read_text(encoding="utf-8-sig")
    header = re.match(r"---[ \t]*\n(.*?)\n---[ \t]*\n", text, re.S)
    require(header, "파일 맨 위에 ---로 구분한 YAML 항목이 필요합니다.")
    info = load(header.group(1))
    require(isinstance(info, dict) and set(info) <= {"ko", "en", "published", "news_category", "preview_image"},
            "공통 항목은 news_category, published, preview_image, ko, en만 사용할 수 있습니다.")
    category = info.get("news_category")
    require(category in categories, f"등록되지 않은 소식 분류 {category}")
    require(isinstance(info.get("published", True), bool), "published는 따옴표 없이 true 또는 false로 적으세요.")
    bodies = re.split(r"^<!-- en -->[ \t]*$", text[header.end():], flags=re.M)
    require(len(bodies) == 2, "한글 본문과 영문 본문 사이에 <!-- en --> 줄을 한 번만 넣으세요.")
    if not info.get("published", True):
        return

    day_route = f"/news/{day.replace('-', '/')}/{slug}/"
    routes = {}
    for lang, body in zip(("ko", "en"), bodies):
        data = info.get(lang)
        require(isinstance(data, dict) and set(data) <= {"title", "summary", "home_title", "preview_image_alt", "permalink"},
                f"{lang} 항목 이름과 들여쓰기를 확인하세요.")
        for field in ("title", "summary"):
            require(present(data.get(field)), f"{lang}.{field} 누락")
        require(present(re.sub(r"<!--.*?-->", "", body, flags=re.S)), f"{lang} 본문 누락")
        default = ("/en" if lang == "en" else "") + day_route
        route = data.get("permalink", default)
        require(present(route) and re.fullmatch(r"/(?:[a-zA-Z0-9_-]+/)+", route)
                and route.startswith("/en/") == (lang == "en"), f"잘못된 {lang} permalink {route}")
        require(route not in seen, f"기존 주소와 중복됩니다. {route}")
        seen.add(route)
        routes[lang] = route
        body_photos(body, photos)

    shared = {"layout": "post", "section": "post", "date": day, "news_category": category}
    if "preview_image" in info:
        name = info["preview_image"]
        photo = photos.get(name)
        shared.update(preview_image=name, preview_image_width=photo["width"], preview_image_height=photo["height"],
                      preview_thumb=photo["thumb"], preview_thumb_width=photo["thumb_width"],
                      preview_center=photo["rotated"])
    # Jekyll treats English pages and Korean posts differently for future dates.
    if published_on > datetime.now(timezone(timedelta(hours=9))).date():
        return
    for lang, folder, other, body in zip(("ko", "en"), ("_posts", "en/news"), ("en", "ko"), bodies):
        fields = dict(shared, **info[lang], lang=lang, alternate=routes[other])
        fields["permalink"] = routes[lang]
        out = root / folder / path.name
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("---\n" + dump(fields) + "---\n\n" + body.strip("\n") + "\n", encoding="utf-8")


def prepare(root: Path):
    """Called once per build on a fresh copy of the sources."""
    root = Path(root)
    require((root / "_news").is_dir(), "_news 폴더가 없습니다.")
    photos = Photos(root)
    categories = load((root / "_data/news_categories.yml").read_text(encoding="utf-8"))
    try:
        gallery(root / "_data/gallery.yml", photos)
    except Exception as exc:
        raise ValueError(f"_data/gallery.yml — {exc}") from exc
    seen = {"/news/", "/en/news/"}
    for path in sorted((root / "_news").glob("*.md")):
        try:
            article(path, root, categories, seen, photos)
        except Exception as exc:
            raise ValueError(f"_news/{path.name} — {exc}") from exc
    (root / "_data/post_media.yml").write_text(dump(photos.items), encoding="utf-8")
