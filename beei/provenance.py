"""One snapshot policy for cached files and downloads."""
import hashlib
from contextlib import contextmanager
from pathlib import Path


def verify_snapshot(name, raw, expected, *, accept_revision=False):
    digest = hashlib.sha256(raw).hexdigest()
    matched = digest == expected
    if not matched and (not accept_revision or name == 'coin'):
        action = ('restore the pinned Coin Metrics snapshot' if name == 'coin' else
                  'restore the reference snapshot or use --accept-revision for a new vintage')
        raise ValueError(f'{name}: SHA-256 mismatch (expected {expected}, got {digest}); {action}')
    return {'sha256': digest, 'expected_sha256': expected,
            'reference_vintage': matched, 'revision_accepted': not matched}


def read_snapshot(root, name, expected, *, accept_revision=False):
    path = Path(root) / name
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise ValueError(f'{name}: cannot read {path}; provide the snapshot or use --download') from exc
    return raw, verify_snapshot(name, raw, expected, accept_revision=accept_revision)


@contextmanager
def source_data(name):
    """Keep parser errors actionable without suppressing their original cause."""
    try:
        yield
    except (ValueError, KeyError, TypeError, IndexError, AttributeError, OverflowError, OSError) as exc:
        raise ValueError(f'{name}: invalid source ({exc}); restore a complete snapshot with the documented schema and units') from exc


def validate_mode(mode):
    if mode not in ('full', 'historical'):
        raise ValueError(f'mode: unsupported {mode!r}; use full or historical')
