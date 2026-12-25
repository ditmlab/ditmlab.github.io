#!/usr/bin/env python3
"""Build the bilingual lab in isolation. No generated fields in the editable files."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
try:
    import checks
    import content
    import records
except ImportError as error:
    sys.exit(f"{error}\n환경을 준비하세요. python3 -m pip install -r requirements.txt")

ROOT=Path(__file__).resolve().parents[1]
IGNORE=shutil.ignore_patterns('.git','.githooks','.github','_site','_tools','node_modules','vendor',
                              '.jekyll-cache','.bundle','.venv','venv','__pycache__','.DS_Store',
                              '.claude','.gemini','.ruby-lsp','.idea','.vscode','docs','scripts',
                              'README.md','requirements.txt','.sass-cache','.build-*')


def stage(source):
    shutil.copytree(ROOT,source,ignore=IGNORE,symlinks=True)
    for p in source.rglob('*'):
        if p.is_symlink():
            raise ValueError(f'심볼릭 링크 대신 파일을 넣으세요. {p.relative_to(source)}')
    # The source image folders are the only inputs. Never reuse stale thumbnails.
    if (source/'assets/thumbs').exists():
        raise ValueError('assets/thumbs는 빌드 전용입니다. 원본을 assets/media에 넣으세요.')
    checks.authoring(source)
    content.prepare(source)
    records.prepare(source)
    return checks.cross_check(source)


def build(command, base=''):
    production = command in ('build','check')
    with tempfile.TemporaryDirectory(prefix='ditm-build-') as tmp:
        source, output = Path(tmp).resolve()/'source',Path(tmp).resolve()/'output'
        config,routes,papers=stage(source)
        env=dict(os.environ, JEKYLL_ENV='production' if production else 'development',
                 BUNDLE_GEMFILE=str(ROOT/'Gemfile'))
        subprocess.run(['bundle','exec','jekyll','build','--safe','--quiet',
                        '--source',str(source),'--destination',str(output),
                        '--baseurl',base],check=True,cwd=source,env=env)
        checks.verify(output,config,routes,papers,production,base)
        if command=='check':
            return
        # Touch the generated destination only after validation succeeds.
        target=ROOT/'_site'
        if target.is_symlink() or (target.exists() and not target.is_dir()):
            raise ValueError('_site 경로를 확인하세요.')
        if target.exists() and any(target.iterdir()) and not (target/'index.html').is_file():
            raise ValueError('_site에 기존 자료가 있습니다. 별도 폴더로 옮겨 주세요.')
        with tempfile.TemporaryDirectory(prefix='.build-',dir=ROOT) as temp:
            previous=Path(temp)/'previous'
            new=Path(temp)/'new'
            shutil.copytree(output,new)
            if target.exists():
                target.rename(previous)
            try:
                new.rename(target)
            except OSError:
                if previous.exists():
                    previous.rename(target)
                raise
    print('생성 폴더 · _site')


def main():
    cli=argparse.ArgumentParser(description='DITM Lab 한영 빌드와 게시 전 점검')
    cli.add_argument('command',choices=['check','build','preview','serve'],
                     help='check 검사 / build 운영용 / preview 미리보기용 / serve 로컬 서버')
    cli.add_argument('--port',default=4000,type=int)
    cli.add_argument('--baseurl',default='',help='미리보기 하위 경로 (예: /b)')
    args=cli.parse_args()
    if args.baseurl and (args.command!='preview' or not args.baseurl.startswith('/') or args.baseurl.endswith('/')):
        cli.error('--baseurl은 preview에서만 /b 형식으로 사용하세요.')
    try:
        build(args.command,args.baseurl)
        if args.command=='serve':
            handler=partial(SimpleHTTPRequestHandler,directory=str(ROOT/'_site'))
            with ThreadingHTTPServer(('127.0.0.1',args.port),handler) as server:
                print(f'http://127.0.0.1:{server.server_port}/ · 갱신은 다른 창에서 python3 _tools/manage.py preview',flush=True)
                server.serve_forever()
    except KeyboardInterrupt:
        return
    except Exception as error:
        sys.exit(f'게시 전 검사 중단 · {error}')


if __name__=='__main__':
    main()
