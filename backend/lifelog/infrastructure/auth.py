import hmac
import os
import re
from pathlib import Path

from ..domain.errors import AuthenticationError, AuthenticationUnavailable

OWNER_PATTERN = r'[a-zA-Z0-9_-]{1,48}'


def load_tokens() -> dict[str, bytes]:
    entries = {'local': os.environ.get('LIFELOG_TOKEN', '')}
    if directory := os.environ.get('LIFELOG_USERS_DIR'):
        for path in Path(directory).glob('*.token'):
            if path.stem == 'local' or not re.fullmatch(OWNER_PATTERN, path.stem):
                raise RuntimeError('Invalid participant token filename')
            entries[path.stem] = path.read_text().strip()
    if any(len(t) < 32 for t in entries.values()) or len(set(entries.values())) != len(entries):
        raise RuntimeError('Configure distinct tokens of at least 32 characters')
    return {owner: token.encode() for owner, token in entries.items()}


class EnvFileTokenAuthenticator:
    def validate_configuration(self) -> None:
        load_tokens()

    def authenticate(self, token: str) -> str:
        candidate = token.lstrip(' ').encode()
        try:
            tokens = load_tokens()
        except (OSError, UnicodeError, RuntimeError):
            raise AuthenticationUnavailable('Authentication unavailable') from None
        for owner, expected in tokens.items():
            if hmac.compare_digest(candidate, expected):
                return owner
        raise AuthenticationError('Invalid token')
