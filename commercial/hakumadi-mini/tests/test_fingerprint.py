import hashlib
import importlib.util
from pathlib import Path
import tempfile
import unittest

MODULE_PATH = Path(__file__).parents[1] / "scripts" / "fingerprint.py"
SPEC = importlib.util.spec_from_file_location("hakumadi_fingerprint", MODULE_PATH)
fingerprint = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(fingerprint)


class FingerprintTests(unittest.TestCase):
    def test_empty_file_known_answer(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "empty.bin"
            path.write_bytes(b"")
            result = fingerprint.fingerprint_file(path)
        self.assertEqual(result["sha256"], "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855")
        self.assertEqual(result["size_bytes"], 0)

    def test_abc_known_answer(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "abc.txt"
            path.write_bytes(b"abc")
            result = fingerprint.fingerprint_file(path)
        self.assertEqual(result["sha256"], "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")

    def test_chunked_large_file(self):
        payload = b"0123456789abcdef" * 200_000
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "large.bin"
            path.write_bytes(payload)
            result = fingerprint.fingerprint_file(path)
        self.assertEqual(result["sha256"], hashlib.sha256(payload).hexdigest())
        self.assertEqual(result["size_bytes"], len(payload))

    def test_verify_match_and_mismatch(self):
        digest = hashlib.sha256(b"abc").hexdigest()
        self.assertEqual(fingerprint.verify_digest(digest, digest.upper()), "MATCH")
        self.assertEqual(fingerprint.verify_digest(digest, hashlib.sha256(b"xyz").hexdigest()), "MISMATCH")

    def test_reject_invalid_expected_digest(self):
        with self.assertRaises(ValueError):
            fingerprint.verify_digest("0" * 64, "not-a-hash")

    def test_reject_missing_file(self):
        with self.assertRaises(ValueError):
            fingerprint.fingerprint_file("/definitely/not/a/real/file")

if __name__ == "__main__":
    unittest.main()
