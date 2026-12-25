"""Pre-push check of branch tips without changing the working tree."""
from pathlib import Path
import os
import subprocess
import sys
import tarfile
import tempfile

root = Path(__file__).resolve().parents[1]
seen = set()
for line in sys.stdin:
    ref, commit, remote, _ = line.split()
    if not remote.startswith('refs/heads/') or not commit.strip('0') or commit in seen:
        continue
    seen.add(commit)
    with tempfile.TemporaryDirectory(prefix='ditm-git-') as tmp:
        src = Path(tmp).resolve()
        archive = src/'source.tar'
        src = src/'tree'
        src.mkdir()
        subprocess.run(['git','archive','--format=tar','-o',str(archive),commit], check=True, cwd=root)
        with tarfile.open(archive) as stream:
            for member in stream:
                if member.isdir():
                    continue
                if not member.isfile() or Path(member.name).is_absolute() or '..' in Path(member.name).parts:
                    sys.exit('Git 보관 파일의 경로 또는 형식을 확인하세요.')
                target = src/member.name
                target.parent.mkdir(parents=True,exist_ok=True)
                with stream.extractfile(member) as f:
                    target.write_bytes(f.read())
        archive.unlink()
        if not (src/'_tools/manage.py').is_file():
            sys.exit(f'{remote}에 DITM 빌드 도구가 없습니다. 이 훅은 새 B안 전용입니다.')
        env=dict(os.environ)
        for key in list(env):
            if key.startswith('GIT_'):
                del env[key]
        if not env.get('BUNDLE_PATH') and (root/'vendor/bundle').is_dir():
            env['BUNDLE_PATH']=str(root/'vendor/bundle')
        print('DITM 검사',remote,commit[:8],flush=True)
        if subprocess.run([sys.executable,'-B','_tools/manage.py','check'],cwd=src,env=env).returncode:
            sys.exit('검사를 통과하지 못해 푸시를 중단했습니다.')
