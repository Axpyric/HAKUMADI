from __future__ import annotations
import base64
from pathlib import Path
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey


def load_or_create_keypair(private_key_path: str | Path) -> tuple[Ed25519PrivateKey, Ed25519PublicKey]:
    path = Path(private_key_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        private = serialization.load_pem_private_key(path.read_bytes(), password=None)
        if not isinstance(private, Ed25519PrivateKey):
            raise TypeError("Signing key is not Ed25519")
    else:
        private = Ed25519PrivateKey.generate()
        pem = private.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
        path.write_bytes(pem)
        try:
            path.chmod(0o600)
        except OSError:
            pass
    return private, private.public_key()


def public_key_b64(public: Ed25519PublicKey) -> str:
    raw = public.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return base64.b64encode(raw).decode("ascii")


def sign_bytes(private: Ed25519PrivateKey, payload: bytes) -> str:
    return base64.b64encode(private.sign(payload)).decode("ascii")


def verify_bytes(public_key_encoded: str, signature_encoded: str, payload: bytes) -> bool:
    try:
        public = Ed25519PublicKey.from_public_bytes(base64.b64decode(public_key_encoded, validate=True))
        signature = base64.b64decode(signature_encoded, validate=True)
        public.verify(signature, payload)
        return True
    except Exception:
        return False
