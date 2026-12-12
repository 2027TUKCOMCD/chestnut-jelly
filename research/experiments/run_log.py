"""Keep reproducible runs and individual breakdowns in the private project directory."""

import hashlib
import json
import platform
import subprocess
import sys
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path

from research.baseline.eval_utils import DEFAULT_BLEND_GRID
from research.baseline.features import FEATURES

ROOT = Path(__file__).resolve().parents[2]


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def save_run(args, summary, individual, model, rounds, *, root=ROOT):
    now = datetime.now(UTC)
    folder = root / '.local/ml/runs' / now.strftime('%Y%m%dT%H%M%S.%fZ')
    folder.mkdir(mode=0o700, parents=True)
    sources = [
        'research/experiments/compare_stress.py',
        'research/experiments/data_centric.py',
        'research/experiments/run_log.py',
        'research/experiments/pmdata.py',
        'research/experiments/etri_daily.sql',
        'research/baseline/features.py',
        'research/baseline/eval_utils.py',
        'uv.lock',
    ]
    history_policy = summary.get('method') == 'history_policy'
    if history_policy:
        sources.append('research/experiments/history_policy.py')
    try:
        commit = subprocess.check_output(
            ['git', 'rev-parse', 'HEAD'], cwd=root, stderr=subprocess.DEVNULL, text=True
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        commit = None
    output = folder / 'summary.json'
    output.write_text(json.dumps(summary, indent=2, allow_nan=False) + '\n')
    data_centric = summary.get('method') == 'data_centric'
    manifest = dict(
        method=summary.get('method', 'compare_stress'),
        created_at=now.isoformat(),
        arguments=sys.argv[1:],
        partition=args.partition,
        timezone=args.timezone,
        input_sha256=digest(args.csv),
        commit=commit,
        source_sha256={p: digest(ROOT / p) for p in sources},
        python=platform.python_version(),
        packages={k: version(k) for k in ('lightgbm', 'numpy', 'scipy', 'duckdb')},
        split=('per-user chronological 60/20/20' if data_centric else
               'per-user chronological 60/20/20, inner last 25% of training'),
        gate=None if history_policy else 'previous day paired and >=3 paired days in 6',
        policy=summary.get('policy', 'blend when sufficient, history otherwise'),
        cutoff='11:00 local',
        features=summary.get('features', ['history', *FEATURES]),
        model=model,
        rounds=rounds,
        blend_grid=None if data_centric or history_policy else DEFAULT_BLEND_GRID,
        summary_sha256=digest(output),
    )
    if individual is not None:
        (folder / 'users.json').write_text(json.dumps(individual, indent=2, allow_nan=False) + '\n')
    (folder / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(f'Run saved in {folder}', file=sys.stderr)
    return folder
