"""Validate editable records, the page graph and GA before allowing a site update."""
from html.parser import HTMLParser
from html import escape
from collections import Counter
from urllib.parse import urlsplit, urljoin, unquote
from pathlib import Path
import re
import unicodedata
from content import load, require


def read(file):
    raw = file.read_text(encoding='utf-8-sig')
    if file.suffix != '.yml':
        match = re.match(r'^---\s*\n(.*?)\n---[ \t]*\n', raw, re.S)
        require(match, f'{file.name} 헤더의 --- 구분선을 확인하세요.')
        raw = match.group(1)
    try:
        return load(raw)
    except Exception as exc:
        raise ValueError(f'{file.name} YAML 오류 · {exc}') from exc


def authoring(src):
    for f in [src/'_config.yml', *sorted((src/'_data').glob('*.yml'))]:
        read(f)
    categories = read(src/'_data/news_categories.yml')
    for name, item in categories.items():
        require(item.get('group') in ['research','life'] and item.get('filter') in ['people','life','results']
                and item.get('ko') and item.get('en'), f'news_categories.yml 분류를 확인하세요. {name}')
    for folder,pat in [('_posts','*'),('en/news','*.md')]:
        require(not any(f.is_file() for f in (src/folder).glob(pat)),
                f'{folder}에 기존 개별 소식 파일이 있습니다. 한영 글을 _news에 이관하고 중복 파일을 확인하세요.')
    for path in (src/'_news').iterdir():
        if not path.name.startswith('.'):
            require(path.is_file() and path.suffix == '.md', f'소식 파일명을 확인하세요. {path.name}')


def cross_check(src):
    config=read(src/'_config.yml')
    domain=urlsplit(config.get('url',''))
    require(domain.scheme=='https' and domain.hostname, '_config.yml에 실제 HTTPS 운영 주소를 지정하세요.')
    require((src/'CNAME').read_text().strip()==domain.hostname, 'CNAME과 _config.yml의 도메인이 다릅니다.')
    require(re.fullmatch('G-[A-Z0-9]+',config.get('google_analytics','')), '_config.yml의 GA4 ID를 확인하세요.')
    routes={}
    for f in [*src.glob('*.html'),*(src/'en').rglob('*.html'),*(src/'_posts').glob('*.md'),*(src/'en/news').glob('*.md')]:
        page=read(f)
        path=page.get('permalink')
        require(path and path not in routes, f'{f.name} 주소가 없거나 중복됩니다. {path}')
        routes[path]=page
    for path,page in routes.items():
        pair=routes.get(page.get('alternate'))
        require(pair and pair['alternate']==path and {page['lang'],pair['lang']}=={'ko','en'},
                f'언어 전환 주소를 확인하세요. {path}')
    def get(name):
        return read(src/'_data'/(name+'.yml'))
    pubs=get('publications')
    for pub in pubs:
        related=pub.get('related_news')
        if related:
            post=routes.get(related,{})
            require(post.get('section')=='post' and post.get('lang')=='ko', f'publications.yml 관련 소식 주소가 공개 국문 글과 일치하지 않습니다. {related}')
    topics=get('research')
    require(len(topics)==len(get('pi')['themes']) and [t.get('id') for t in topics]==['ai','platforms','innovation'],
            'research.yml의 세 질문과 pi.yml의 연구 분야 순서를 확인하세요.')
    for t in topics:
        require(t.get('url') and sum(p.get('url')==t['url'] for p in pubs)==1,
                f"research.yml의 {t['id']} 대표 사례 URL이 publications.yml과 일치하지 않습니다.")
        for lang in ['ko','en']:
            for key in ['art','question','description','example']:
                require(t.get(lang,{}).get(key),f"research.yml {t['id']}.{lang}.{key} 누락")
    return config,routes,pubs


class Inspector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids=set()
        self.refs=[]
        self.papers=[]
        self.missing_alt=0
    def handle_starttag(self, tag, attrs):
        attrs=dict(attrs)
        if attrs.get('id'):
            self.ids.add(attrs['id'])
        if tag=='img' and 'alt' not in attrs:
            self.missing_alt+=1
        if tag=='article' and 'data-top' in attrs:
            self.papers.append((attrs['data-top'],attrs.get('data-student')))
        for attr in ('src','href','poster'):
            if attr in attrs:
                self.refs.append(attrs[attr])
        if attrs.get('srcset'):
            self.refs.extend(item.strip().split()[0] for item in attrs['srcset'].split(',') if item.strip())


def verify(dst,config,routes,pubs,production,base=''):
    host=config['url'].rstrip('/')
    ga=config['google_analytics']
    def pagefile(route):
        return route.lstrip('/') + ('index.html' if route.endswith('/') else '')
    pages={}
    for path,spec in routes.items():
        fp=dst/pagefile(path)
        require(fp.is_file(), f'생성되지 않은 페이지 {path}')
        body=fp.read_text(encoding='utf-8')
        require(body.count(ga)==int(production) and body.count('googletagmanager.com/gtag/js?id=')==int(production),
                f'{path} GA4 누락 또는 중복')
        require(not re.search(r'Liquid (?:error|syntax error):',body), f'{path} Liquid 출력 오류')
        info=Inspector()
        info.feed(body)
        require(not info.missing_alt, f'{path} 사진 설명 속성이 빠졌습니다.')
        if spec['section']=='publications':
            counts=Counter(('1' if p.get('featured') else '0','1' if p.get('students') else '0') for p in pubs)
            require(Counter(info.papers)==counts,f'{path} 논문 수나 필터 표시 오류')
            for paper in pubs:
                for key in ('title', 'venue', 'authors'):
                    text = paper.get(key+'_en', paper[key]) if spec['lang']=='en' else paper[key]
                    require(escape(text).replace('&#x27;','&#39;') in body.replace('&#x27;','&#39;'),
                            f"{path} 논문 {key} 확인 필요 · {text}")
        if spec['section']=='members':
            links=Counter(info.refs)
            for paper in pubs:
                if paper.get('students') and paper.get('url'):
                    require(links[paper['url']] >= len(paper['students']),
                            f"{path} 학생 연구 성과 링크 누락 · {paper['title']}")
        pages[path]=info
    errors=[]
    for path,info in pages.items():
        for ref in info.refs:
            if not ref or ref.lower().startswith(('javascript:', 'file:')):
                errors.append(f'{path} 잘못된 주소 {ref}')
                continue
            url=urlsplit(urljoin(host+base+path,ref))
            if url.netloc!=urlsplit(host).netloc or url.scheme not in ('https','http'):
                continue
            route=unicodedata.normalize('NFC',unquote(url.path))
            if base and route.startswith(base+'/'):
                route=route[len(base):]
            fp=dst/pagefile(route)
            if not fp.is_file() or fp.stat().st_size==0:
                errors.append(f'{path} 연결할 파일이 없습니다. {ref}')
            elif url.fragment and route in pages and unquote(url.fragment) not in pages[route].ids:
                errors.append(f'{path} 내부 위치를 찾을 수 없습니다. {ref}')
    require(not errors,'\n'.join(errors[:12]))
    for folder in ['_news','_data','_tools','.github','.git','_posts','.githooks','requirements.txt','README.md','Gemfile','docs','scripts']:
        require(not (dst/folder).exists(), f'운영 파일에 원고 또는 도구가 들어갔습니다. {folder}')
    news=sum(p['section']=='post' and p['lang']=='ko' for p in routes.values())
    print(f"구성원 반응형 사진 · {len(list((dst/'assets/thumbs/people').glob('*.webp')))}개")
    print(f"검사 통과 · HTML {len(pages)}개 · 한영 소식 {news}쌍 · 논문 {len(pubs)}편 · 학생 참여 {sum(bool(p.get('students')) for p in pubs)}편 · WebP {len(list((dst/'assets/thumbs').glob('*.webp')))}개 · GA4 "+('페이지별 1회' if production else '제외'))
