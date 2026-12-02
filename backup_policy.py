"""Verified, exclusive backups; no fallback or modification of original resources."""
import hashlib
import json
import os
from pathlib import Path
import shutil
from datetime import datetime
import uuid


def digest(path):
    result = hashlib.sha256()
    with open(path, 'rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            result.update(block)
    return result.hexdigest()


def validate_settings(settings, sources=()):
    mode = settings.get('backup_mode', 'local')
    if mode not in ('local', 'fixed'):
        raise ValueError('알 수 없는 백업 모드입니다. 설정을 확인해 주세요.')
    if mode == 'local':
        return
    root_text = settings.get('backup_folder', '')
    if not isinstance(root_text, str) or not root_text.strip():
        raise ValueError('고정 백업 폴더를 지정해 주세요.')
    root = Path(root_text)
    if not root.is_absolute() or not root.is_dir():
        raise ValueError('기존의 절대 경로 폴더를 선택해 주세요.')
    root = root.resolve()
    if root.parent == root or any(p.name.lower() == '.aseprite_backup' for p in (root, *root.parents)):
        raise ValueError('드라이브 루트 또는 기존 백업 영역은 선택할 수 없습니다.')
    if any(Path(source).resolve().parent == root for source in sources):
        raise ValueError('고정 폴더는 원본 파일이 있는 폴더와 다르게 지정해 주세요.')


def backup_directory(source, settings):
    validate_settings(settings, [source])
    source = Path(source).resolve()
    if any(p.name.lower() == '.aseprite_backup' for p in source.parents):
        raise ValueError('백업 파일 자체는 원본으로 수정할 수 없습니다.')
    if settings.get('backup_mode', 'local') == 'local':
        return source.parent / '.aseprite_backup'
    parent_key = os.path.normcase(str(source.parent))
    key = hashlib.sha256(parent_key.encode('utf-8')).hexdigest()[:16]
    return Path(settings['backup_folder']).resolve() / '.aseprite_backup' / (source.parent.name[:40] + '_' + key)


def describe(settings, sources=()):
    validate_settings(settings, sources)
    if settings.get('backup_mode', 'local') == 'local':
        return '각 원본 폴더의 .aseprite_backup'
    return str(Path(settings['backup_folder']).resolve() / '.aseprite_backup') + '\n원본 폴더별 구분 저장'


def create_backup(source, settings):
    source = Path(source).resolve()
    destination = backup_directory(source, settings)
    before = digest(source)
    generated_root = destination if settings.get('backup_mode', 'local') == 'local' else destination.parent
    if generated_root.is_symlink() or (hasattr(generated_root, 'is_junction') and generated_root.is_junction()):
        raise OSError('백업 영역의 링크/정션은 허용하지 않습니다.')
    destination.mkdir(parents=True, exist_ok=True)
    if destination.is_symlink() or (hasattr(destination, 'is_junction') and destination.is_junction()):
        raise OSError('백업 하위 폴더의 링크/정션은 허용하지 않습니다.')
    if settings.get('backup_mode', 'local') == 'fixed':
        marker = destination / '.backup_source.json'
        if marker.is_symlink():
            raise OSError('백업 매핑 링크는 허용하지 않습니다.')
        mapping = {'source_directory': str(source.parent), 'version': 1}
        try:
            with marker.open('x', encoding='utf-8') as stream:
                json.dump(mapping, stream, ensure_ascii=False)
        except FileExistsError:
            if json.loads(marker.read_text(encoding='utf-8')) != mapping:
                raise OSError('백업 원본 경로 매핑이 일치하지 않습니다.')
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    final = destination / f'{source.stem}_{timestamp}_{uuid.uuid4().hex[:12]}{source.suffix}'
    partial = final.with_name(final.name + '.partial')
    with source.open('rb') as input_stream, partial.open('xb') as output_stream:
        shutil.copyfileobj(input_stream, output_stream)
        output_stream.flush()
        os.fsync(output_stream.fileno())
    if digest(partial) != before or digest(source) != before:
        raise OSError('백업 SHA-256 검증 실패 또는 백업 중 원본 변경 감지')
    # Same-directory Windows rename refuses existing destinations.
    if os.name == 'nt':
        os.rename(partial, final)
    else:
        os.link(partial, final)
        partial.unlink()
    return str(final)
