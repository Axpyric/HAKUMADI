from security.signing.ed25519 import load_or_create_keypair, public_key_b64


def local_identity(private_key_path: str) -> dict:
    _, public = load_or_create_keypair(private_key_path)
    return {"identity_type": "local-ed25519-key", "public_key": public_key_b64(public)}
