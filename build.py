#!/usr/bin/env python3
"""Scan works/<category>/ and write works.js + thumbs/ for index.html.

Locally:  pip install pillow && python build.py && python -m http.server
On GitHub it runs on every push (.github/workflows/pages.yml).
"""
import json
import re
import subprocess
from pathlib import Path
from urllib.parse import quote

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent
WORKS, THUMBS = ROOT / 'works', ROOT / 'thumbs'
IMAGES = {'.jpg', '.jpeg', '.jfif', '.png', '.webp', '.gif'}
VIDEOS = {'.mp4', '.webm'}
THUMB_W = 800


def natural(s):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r'(\d+)', s)]


def order(names, pins, times):
    """Pinned first (in config order), then newest upload, then by name."""
    return sorted(names, key=lambda n: (pins.index(n) if n in pins else len(pins), -times.get(n, 0),
                                        natural(n.rsplit('.', 1)[0]), n))


def title(stem):
    """'TheFinalsLogo+Twitch pack' -> 'The Finals Logo Twitch pack'."""
    s = re.sub(r'[_+\-]+', ' ', stem)
    s = re.sub(r'(?<=[a-zа-яё])(?=[A-ZА-ЯЁ])|(?<=[A-Za-zА-Яа-яЁё])(?=\d)', ' ', s)
    s = ' '.join(s.split())
    return s[:1].upper() + s[1:]


def upload_times():
    """{'works/Cat/file.png': unix time of the commit that added it}; {} outside git."""
    try:
        out = subprocess.run(
            ['git', '-c', 'core.quotePath=false', 'log', '--diff-filter=AR', '--relative',
             '--format=@%ct', '--name-only', '--', 'works'],
            cwd=ROOT, capture_output=True, text=True, encoding='utf-8', check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return {}
    times, t = {}, 0
    for line in out.splitlines():
        if line.startswith('@'):
            t = int(line[1:])
        elif line:
            times.setdefault(line, t)  # log is newest first
    return times


def work(f):
    rel = f.relative_to(ROOT).as_posix()
    item = {'src': quote(rel), 'title': title(f.stem)}
    if f.suffix.lower() in VIDEOS:
        return item | {'video': True}
    thumb = THUMBS / f.relative_to(WORKS).parent / (f.name + '.webp')
    with Image.open(f) as im:
        w, h = im.size
        if im.getexif().get(0x0112, 1) > 4:  # EXIF says rotated 90°
            w, h = h, w
        if not thumb.exists() or thumb.stat().st_mtime < f.stat().st_mtime:
            thumb.parent.mkdir(parents=True, exist_ok=True)
            im = ImageOps.exif_transpose(im)
            im.thumbnail((THUMB_W, THUMB_W * 4))
            im.convert('RGBA' if im.has_transparency_data else 'RGB').save(thumb, 'WEBP', quality=80)
    return item | {'thumb': quote(thumb.relative_to(ROOT).as_posix()), 'w': w, 'h': h}


def main():
    config = json.loads((ROOT / 'categories.json').read_text(encoding='utf-8'))
    known = {c['folder']: c for c in config}
    folders = [c['folder'] for c in config if (WORKS / c['folder']).is_dir()]
    folders += sorted((p.name for p in WORKS.iterdir() if p.is_dir() and p.name not in known), key=natural)
    times = upload_times()
    cats = []
    for folder in folders:
        cfg = known.get(folder, {})
        pins = cfg.get('pin', [])
        files = {}
        for f in (WORKS / folder).iterdir():
            if not f.is_file() or f.name.startswith('.'):
                continue
            if f.suffix.lower() in IMAGES | VIDEOS:
                files[f.name] = f
            else:
                print(f'::warning::Пропущен {f.relative_to(ROOT)} — формат не поддерживается')
        for p in pins:
            if p not in files:
                print(f'::warning::categories.json: в папке {folder} нет файла {p}')
        names = order(list(files), pins, {n: times.get(f.relative_to(ROOT).as_posix(), 0) for n, f in files.items()})
        items = []
        for n in names:
            try:
                items.append(work(files[n]))
            except OSError as e:
                print(f'::warning::Не удалось открыть {files[n].relative_to(ROOT)}: {e}')
        if items:
            slug = re.sub(r'\s+', '-', folder.strip().lower())
            cats.append({'id': slug, 'ru': cfg.get('ru', folder), 'en': cfg.get('en', folder), 'items': items})
    (ROOT / 'works.js').write_text(
        'window.WORKS = ' + json.dumps(cats, ensure_ascii=False, indent=1) + ';\n', encoding='utf-8')
    print(f'works.js: {len(cats)} категорий, {sum(len(c["items"]) for c in cats)} работ')


if __name__ == '__main__':
    main()
