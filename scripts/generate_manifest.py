#!/usr/bin/env python3
import os
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
manual = root / 'manual_conversion'
manifest = {
    'title': 'palpasa',
    'total_pages': 0,
    'images_root': 'manual_conversion',
    'batches': {},
}

if not manual.exists():
    print('manual_conversion folder not found at', manual)
    raise SystemExit(1)

all_images = []
for batch in sorted(manual.iterdir()):
    if batch.is_dir():
        imgs = sorted([p.name for p in batch.iterdir() if p.suffix.lower() in ('.jpg', '.jpeg', '.png')])
        manifest['batches'][batch.name] = imgs
        all_images.extend([str((batch / img).relative_to(root)) for img in imgs])

manifest['total_pages'] = len(all_images)
manifest['all_images'] = all_images

out = root / 'palpasa_manifest.json'
with out.open('w', encoding='utf-8') as f:
    json.dump(manifest, f, ensure_ascii=False, indent=2)

print('Wrote', out)
