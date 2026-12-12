"""Start the pilot HTTPS server with locally generated credentials."""
import os
from pathlib import Path

import uvicorn

folder = Path(__file__).resolve().parent.parent / '.local'
if not (folder / 'server.pem').exists():
    raise SystemExit('First run: python backend/prepare_local.py --ip YOUR_MAC_LAN_IP')
os.environ['LIFELOG_TOKEN'] = (folder / 'token').read_text().strip()
os.environ['LIFELOG_USERS_DIR'] = str(folder / 'users')
if __name__ == '__main__':
    uvicorn.run('lifelog.main:app', host='0.0.0.0', port=8443,
                ssl_certfile=str(folder / 'server.pem'), ssl_keyfile=str(folder / 'server.key'),
                access_log=False)
