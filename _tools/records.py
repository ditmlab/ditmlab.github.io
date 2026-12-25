"""Build shared contact details and linked member achievements in the staging tree."""
from pathlib import Path
import re
from urllib.parse import urlsplit

import yaml
from content import portrait


def _text(row, name, where):
    value = row.get(name)
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise ValueError(f"{where}: {name}에 앞뒤 공백 없는 문자열을 입력하세요.")
    return value


def _location(loc):
    where = "_data/location.yml"
    if not isinstance(loc, dict):
        raise ValueError(f"{where}: 연락처 정보를 확인하세요.")
    for lang in ("ko", "en"):
        if not isinstance(loc.get(lang), dict):
            raise ValueError(f"{where}: {lang} 항목이 필요합니다.")
        for field in ("street", "university", "campus", "building"):
            _text(loc[lang], field, f"{where} {lang}")
    for field in ("student_room", "faculty_room"):
        if type(loc.get(field)) is int:
            loc[field] = str(loc[field])
        number = _text(loc, field, where)
        if number.endswith("호") or number.lower().startswith("room "):
            raise ValueError(f"{where}: {field}에 'Room', '호'를 제외한 호실만 적으세요.")
    if not re.fullmatch(r"[0-9]{5}", _text(loc, "postcode", where)):
        raise ValueError(f"{where}: 우편번호를 다섯 자리 문자열로 적으세요.")
    if not re.fullmatch(r"[^@\s?&#]+@[^@\s?&#]+\.[^@\s?&#]+", _text(loc, "email", where)):
        raise ValueError(f"{where}: 이메일 주소를 확인하세요.")
    phone = _text(loc, "phone", where)
    if not re.fullmatch(r"0[1-9][0-9]?-[0-9]{3,4}-[0-9]{4}", phone):
        raise ValueError(f"{where}: 전화번호는 지역번호와 하이픈을 포함해 적으세요.")
    loc["phone_en"] = "+82-" + phone[1:]
    loc["tel"] = loc["phone_en"].replace("-", "")
    ko, en = loc["ko"], loc["en"]
    loc.setdefault("map_query", f"{ko['university']} {ko['building']}")
    _text(loc, "map_query", where)
    ko["intro"] = f"연구실은 {ko['campus']} {ko['building']}에 있습니다. 방문이나 문의는 이메일로 먼저 알려 주세요."
    en["intro"] = f"You will find us in {en['building']} on the {en['campus']}. Email is the best way to start."


def _profiles(members):
    path = "_data/members.yml"
    if not isinstance(members, dict) or not isinstance(members.get("current"), dict):
        raise ValueError(f"{path}: current 항목이 필요합니다.")
    groups = members["current"]
    unknown = (set(groups) - {"phd", "ms", "visiting"}) | (set(members) - {"current", "alumni"})
    if unknown:
        raise ValueError(f"{path}: 구성원 페이지에 정의되지 않은 분류 {unknown}")
    profiles = {}
    for group, rows in [*groups.items(), ("alumni", members.get("alumni"))]:
        if rows is None:
            continue
        if not isinstance(rows, list):
            raise ValueError(f"{path}: {group}에 구성원 목록을 입력하세요.")
        for i, member in enumerate(rows, 1):
            where = f"{path} {group} #{i}"
            if not isinstance(member, dict):
                raise ValueError(f"{where}: 구성원 항목을 확인하세요.")
            key = _text(member, "id", where)
            if key in profiles:
                raise ValueError(f"{where}: 중복된 구성원 id '{key}'")
            if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", key):
                raise ValueError(f"{where}: id에는 영문 소문자, 숫자, 하이픈, 밑줄만 사용하세요.")
            if "achievements" in member:
                raise ValueError(f"{where}: achievements 대신 publications.yml이나 student_works.yml의 students에 id를 넣으세요.")
            _text(member, "name_ko" if member.get("name_ko") else "name_en", where)
            _text(member, "role", where)
            profiles[key] = member
    return profiles


def _link(profiles, papers, other):
    seen = {}
    for filename, rows in (("publications", papers), ("student_works", other)):
        published = filename == "publications"
        if not isinstance(rows, list):
            raise ValueError(f"_data/{filename}.yml: 목록을 입력하세요. 비울 때는 []로 적으세요.")
        for i, item in enumerate(rows, 1):
            where = f"_data/{filename}.yml #{i}"
            if not isinstance(item, dict):
                raise ValueError(f"{where}: 연구 성과 항목을 확인하세요.")
            title = _text(item, "title", where)
            _text(item, "venue", where)
            year = item.get("year")
            if type(year) is not int or not 1000 <= year <= 9999:
                raise ValueError(f"{where}: year는 따옴표 없이 네 자리 숫자로 입력하세요.")
            if published:
                _text(item, "authors", where)
                if type(item.get("featured", False)) is not bool:
                    raise ValueError(f"{where}: featured는 true 또는 false로 적으세요.")
            for field in ("title_en", "authors_en", "venue_en", "award", "award_en"):
                if field in item:
                    _text(item, field, where)
            indexes = item.get("indexes", [])
            if not isinstance(indexes, list) or any(not isinstance(v, str) or not v.strip() for v in indexes):
                raise ValueError(f"{where}: indexes는 목록으로 입력하세요. 예시 [KCI]")

            # A talk and a journal article can have the same title. DOIs are global.
            keys = [(filename, year, " ".join(title.casefold().split()))]
            if item.get("url"):
                url = urlsplit(_text(item, "url", where))
                if url.scheme not in ("https", "http") or not url.hostname:
                    raise ValueError(f"{where}: URL은 http 또는 https 주소로 적으세요.")
                if url.hostname in ("doi.org", "dx.doi.org"):
                    keys.append(("doi", url.path.strip("/").casefold()))
            for key in keys:
                if key in seen:
                    raise ValueError(f"{where}: {seen[key]}와 중복된 제목 또는 DOI입니다. 공동 저자는 한 항목의 students에 적으세요.")
                seen[key] = where

            if "student_involved" in item or "student" in item or "student_ids" in item:
                raise ValueError(f"{where}: 학생 참여는 students에 구성원 id를 적으면 자동으로 표시됩니다.")
            ids = item.get("students", [])
            if not isinstance(ids, list) or (not published and not ids):
                raise ValueError(f"{where}: students에 구성원 id 목록을 적으세요.")
            if published:
                item["student_involved"] = bool(ids)
            linked = set()
            for key in ids:
                if not isinstance(key, str) or key not in profiles:
                    raise ValueError(f"{where}: members.yml에 등록되지 않은 구성원 id '{key}'")
                if key in linked:
                    raise ValueError(f"{where}: students에 '{key}'가 중복되었습니다.")
                linked.add(key)
                # Keep venue classification (note) separate from a member's award.
                work = {field: item[field] for field in
                        ("title", "title_en", "year", "venue", "venue_en", "url", "type")
                        if field in item}
                if indexes:
                    work["indexes"] = indexes.copy()
                if published:
                    work["type"] = "Paper"
                for suffix in ("", "_en"):
                    if "award" + suffix in item:
                        work["note" + suffix] = item["award" + suffix]
                profiles[key].setdefault("achievements", []).append(work)
    for member in profiles.values():
        if member.get("achievements"):
            member["achievements"].sort(key=lambda work: work["year"])


def prepare(root: Path):
    """Use a fresh copy. Authoring files remain outside the generated Jekyll tree."""
    data = Path(root) / "_data"

    def load(name):
        path = data / (name + ".yml")
        return yaml.safe_load(path.read_text(encoding="utf-8"))

    location, members, papers = load("location"), load("members"), load("publications")
    _location(location)
    people = _profiles(members)
    _link(people, papers, load("student_works"))
    for person in people.values():
        portrait(root, person, (112, 224, 336))
    pi = load("pi")
    portrait(root, pi, (112, 224, 272, 400, 544, 752))
    for name, value in (("location", location), ("members", members), ("publications", papers), ("pi", pi)):
        text = yaml.safe_dump(value, allow_unicode=True, sort_keys=False, width=1000)
        (data / (name + ".yml")).write_text(text, encoding="utf-8")
