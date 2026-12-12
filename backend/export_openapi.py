"""Export deterministic OpenAPI JSON from lifelog.main:app without a database."""

import argparse
import difflib
import json
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent
REPO_ROOT = BACKEND_DIR.parent
DEFAULT_OUTPUT = REPO_ROOT / 'docs' / 'api' / 'openapi.json'

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


def render_openapi() -> str:
    from lifelog.main import app

    return json.dumps(app.openapi(), indent=2, sort_keys=True, ensure_ascii=False) + '\n'


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=DEFAULT_OUTPUT, help='Destination JSON path')
    parser.add_argument(
        '--check',
        action='store_true',
        help='Exit non-zero if the exported OpenAPI JSON differs from the committed file',
    )
    args = parser.parse_args(argv)
    rendered = render_openapi()

    if args.check:
        if not args.output.exists():
            print(f'Missing OpenAPI schema: {args.output}', file=sys.stderr)
            return 1
        current = args.output.read_text(encoding='utf-8')
        if current != rendered:
            diff = difflib.unified_diff(
                current.splitlines(keepends=True),
                rendered.splitlines(keepends=True),
                fromfile=str(args.output),
                tofile='generated',
            )
            sys.stderr.writelines(diff)
            print('Run `mise run api:export` to update docs/api/openapi.json.', file=sys.stderr)
            return 1
        return 0

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(rendered, encoding='utf-8')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
