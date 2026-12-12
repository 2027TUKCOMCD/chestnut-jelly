"""Issue one pilot participant's local credential without printing its value."""
import argparse
import os
import re
import secrets
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('participant', help='Anonymous participant ID, e.g. pilot01')
args = parser.parse_args()
if not re.fullmatch(r'[a-zA-Z0-9_-]{1,48}', args.participant) or args.participant == 'local':
    parser.error('Use 1–48 letters, digits, dashes or underscores and reserve local for the original owner.')
folder = Path(__file__).resolve().parent.parent / '.local'
if not (folder / 'token').is_file():
    parser.error('Prepare the local server first.')
os.umask(0o077)
directory = folder / 'users'
directory.mkdir(exist_ok=True)
path = directory / (args.participant + '.token')
try:
    with path.open('x') as stream:
        stream.write(secrets.token_urlsafe(32))
except FileExistsError:
    parser.error('A token already exists for this participant.')
print(f'Created {path}.')
