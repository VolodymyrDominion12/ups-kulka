"""Authenticated encryption for admin-configured integration secrets (ADR 0005).

Uses Encrypt-then-MAC with domain-separated HKDF-style HMAC-SHA256 subkeys:
- per-secret random 16-byte nonce;
- CTR keystream via HMAC-SHA256(enc_key, nonce || counter_be4);
- 32-byte authentication tag via HMAC-SHA256(mac_key, b"v1" || nonce || ciphertext).
Wire format: "v1:" + urlsafe_b64(nonce + tag + ciphertext).
"""

import base64
import hashlib
import hmac
import secrets
import struct

_VERSION_PREFIX = "v1:"
_NONCE_BYTES = 16
_TAG_BYTES = 32


class HmacSecretCipher:
    def __init__(self, master_key: str) -> None:
        if not master_key:
            raise ValueError("Master key for integration secrets must not be empty")
        raw = master_key.encode("utf-8")
        self._enc_key = hmac.new(raw, b"ups-kulka:integrations:enc:v1", hashlib.sha256).digest()
        self._mac_key = hmac.new(raw, b"ups-kulka:integrations:mac:v1", hashlib.sha256).digest()

    def encrypt(self, plaintext: str) -> str:
        data = plaintext.encode("utf-8")
        nonce = secrets.token_bytes(_NONCE_BYTES)
        ciphertext = self._xor_stream(nonce, data)
        tag = self._mac(nonce, ciphertext)
        token = base64.urlsafe_b64encode(nonce + tag + ciphertext).decode("ascii")
        return f"{_VERSION_PREFIX}{token}"

    def decrypt(self, ciphertext_token: str) -> str:
        if not ciphertext_token.startswith(_VERSION_PREFIX):
            raise ValueError("Unsupported encrypted secret version")
        payload = base64.urlsafe_b64decode(ciphertext_token.removeprefix(_VERSION_PREFIX))
        if len(payload) < _NONCE_BYTES + _TAG_BYTES:
            raise ValueError("Corrupted encrypted secret payload")
        nonce = payload[:_NONCE_BYTES]
        tag = payload[_NONCE_BYTES : _NONCE_BYTES + _TAG_BYTES]
        ciphertext = payload[_NONCE_BYTES + _TAG_BYTES :]
        expected_tag = self._mac(nonce, ciphertext)
        if not hmac.compare_digest(tag, expected_tag):
            raise ValueError("Encrypted secret failed authentication check")
        return self._xor_stream(nonce, ciphertext).decode("utf-8")

    def mask(self, plaintext: str) -> str:
        clean = plaintext.strip()
        if not clean:
            return ""
        if len(clean) >= 8:
            return f"••••{clean[-4:]}"
        return "••••"

    def _mac(self, nonce: bytes, ciphertext: bytes) -> bytes:
        return hmac.new(self._mac_key, b"v1" + nonce + ciphertext, hashlib.sha256).digest()

    def _xor_stream(self, nonce: bytes, data: bytes) -> bytes:
        out = bytearray(len(data))
        offset = 0
        counter = 0
        while offset < len(data):
            block = hmac.new(
                self._enc_key, nonce + struct.pack(">I", counter), hashlib.sha256
            ).digest()
            chunk = data[offset : offset + len(block)]
            for idx, byte in enumerate(chunk):
                out[offset + idx] = byte ^ block[idx]
            offset += len(chunk)
            counter += 1
        return bytes(out)
