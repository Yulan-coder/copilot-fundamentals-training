#!/usr/bin/env python3
"""Fix remaining globex -> chroma renamings"""
import os
import re
from pathlib import Path

root = Path(__file__).parent
replacements = [
    ('globex_demo', 'chroma_demo'),
    ('GlobexService', 'ChromaService'),
    ('globex_add_item', 'chroma_add_item'),
    ('globex_remove_item', 'chroma_remove_item'),
    ('globex_list_items', 'chroma_list_items'),
    ('globex_slugify', 'chroma_slugify'),
    ('globex_generate_id', 'chroma_generate_id'),
    ('globex_timestamp', 'chroma_timestamp'),
    ('from app.globex_service', 'from app.chroma_service'),
    ('from globex_service', 'from chroma_service'),
    ('from app.globex_utils', 'from app.chroma_utils'),
    ('globex_setting_', 'chroma_setting_'),
    ('Globex', 'Chroma'),
    ('globex', 'chroma'),
]

for fpath in root.rglob('*'):
    if fpath.is_file() and fpath.suffix in ['.py', '.yaml', '.md']:
        try:
            content = fpath.read_text(encoding='utf-8', errors='ignore')
            original = content
            for old, new in replacements:
                content = content.replace(old, new)
            if content != original:
                fpath.write_text(content, encoding='utf-8')
                print(f"✓ {fpath.relative_to(root)}")
        except Exception as e:
            print(f"✗ {fpath.relative_to(root)}: {e}")

print("\nDone!")
