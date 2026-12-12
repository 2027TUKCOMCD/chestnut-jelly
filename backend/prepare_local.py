"""Create a private local CA and HTTPS certificate for one development Mac IP."""
import argparse
import ipaddress
import os
import secrets
import subprocess
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('--ip', required=True, help='Mac LAN IPv4/IPv6 address; iPhone must reach it')
args = parser.parse_args()
ip = str(ipaddress.ip_address(args.ip))
folder = Path(__file__).resolve().parent.parent / '.local'
if folder.exists() and any(p.name != 'ml' for p in folder.iterdir()):
    raise SystemExit('.local already exists; reuse it. Do not overwrite active keys.')
folder.mkdir(mode=0o700, exist_ok=True)
os.umask(0o077)
with (folder / 'token').open('x') as stream:
    stream.write(secrets.token_urlsafe(32))
(folder / 'ca.cnf').write_text('''[req]
distinguished_name=dn
x509_extensions=ca
prompt=no
[dn]
CN=Lifelog Local CA
[ca]
basicConstraints=critical,CA:TRUE
keyUsage=critical,keyCertSign,cRLSign
subjectKeyIdentifier=hash
''')
(folder / 'server.ext').write_text(f'''basicConstraints=critical,CA:FALSE
keyUsage=critical,digitalSignature,keyEncipherment
extendedKeyUsage=serverAuth
subjectAltName=IP:{ip},IP:127.0.0.1,DNS:localhost
authorityKeyIdentifier=keyid,issuer
''')
def run(*args):
    subprocess.run(['openssl', *args], cwd=folder, check=True, capture_output=True)
run('req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-keyout', 'ca.key', '-out', 'ca.pem',
    '-days', '30', '-config', 'ca.cnf')
run('req', '-newkey', 'rsa:2048', '-nodes', '-keyout', 'server.key', '-out', 'server.csr',
    '-subj', '/CN=Lifelog Server')
run('x509', '-req', '-in', 'server.csr', '-CA', 'ca.pem', '-CAkey', 'ca.key', '-CAcreateserial',
    '-out', 'server.pem', '-days', '30', '-extfile', 'server.ext')
run('x509', '-in', 'ca.pem', '-outform', 'DER', '-out', 'Lifelog-CA.cer')
print(f'Created local credentials in {folder}\nServer URL: https://{ip}:8443')
print('Only transfer Lifelog-CA.cer to iPhone. Never share .key files. Token is in .local/token.')
