"""Local credentials and API access. Desktop builds use the macOS Keychain."""
import json
import os
import secrets
from pathlib import Path
from cryptography.fernet import Fernet


class Vault:
    def __init__(self, directory):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        self.key_path = self.directory / 'vault.key'
        self.path = self.directory / 'connections.enc'
        self.keyring = None
        if os.sys.platform == 'darwin':
            import keyring
            self.keyring = keyring
            key = keyring.get_password('Clipdesk', 'vault-key')
            if not key:
                key = Fernet.generate_key().decode()
                keyring.set_password('Clipdesk', 'vault-key', key)
        else:
            if not self.key_path.exists():
                fd = os.open(self.key_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
                with os.fdopen(fd, 'wb') as output:
                    output.write(Fernet.generate_key())
            key = self.key_path.read_bytes()
        self.cipher = Fernet(key)

    def read(self):
        if not self.path.exists():
            return {}
        return json.loads(self.cipher.decrypt(self.path.read_bytes()))

    def write(self, values):
        temporary = self.path.with_suffix('.tmp')
        temporary.write_bytes(self.cipher.encrypt(json.dumps(values).encode()))
        temporary.chmod(0o600)
        temporary.replace(self.path)


def api_token(directory):
    path = Path(directory) / 'api-token'
    if not path.exists():
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(fd, 'w') as output:
            output.write(secrets.token_urlsafe(32))
    return path.read_text().strip()
