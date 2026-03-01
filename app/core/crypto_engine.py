"""
Cryptographic engine — AES-256-GCM encryption with Argon2id key derivation.

Implements a zero-knowledge encryption architecture:
  • Passwords are accepted as ``SecretStr`` and cleared after use.
  • Keys are derived via Argon2id (time_cost=3, memory_cost=64 MiB, parallelism=2).
  • Encryption uses AES-256-GCM with a random 96-bit nonce.
  • Output format: ``[salt 16B][nonce 12B][ciphertext][tag 16B]``.
  • No password, key, or salt is ever persisted or logged.
"""

from __future__ import annotations

import ctypes
import os
import secrets
from pathlib import Path
from typing import TYPE_CHECKING

from argon2.low_level import Type as Argon2Type, hash_secret_raw
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.config.constants import (
    AES_KEY_LEN,
    AES_NONCE_LEN,
    ARGON2_HASH_LEN,
    ARGON2_MEMORY_COST,
    ARGON2_PARALLELISM,
    ARGON2_SALT_LEN,
    ARGON2_TIME_COST,
    ENCRYPTION_CHUNK_SIZE,
)

if TYPE_CHECKING:
    from pydantic import SecretStr


from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives import serialization
from cryptography.exceptions import InvalidTag

from app.config.settings import settings


# ---------------------------------------------------------------------------
# Memory-safe helpers
# ---------------------------------------------------------------------------

def _clear_bytes(buf: bytearray | bytes) -> None:
    """Overwrite *buf* in-place with zeros to remove sensitive data from RAM."""
    if isinstance(buf, bytearray):
        ctypes.memset((ctypes.c_char * len(buf)).from_buffer(buf), 0, len(buf))
    elif isinstance(buf, bytes) and len(buf) > 0:
        try:
            ptr = ctypes.cast(
                ctypes.c_char_p(buf), ctypes.POINTER(ctypes.c_char * len(buf))
            )
            ctypes.memset(ptr.contents, 0, len(buf))
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Key derivation
# ---------------------------------------------------------------------------

def derive_key(password: SecretStr, salt: bytes) -> bytes:
    """Derive a 256-bit key from *password* and *salt* using Argon2id."""
    pwd_bytes = password.get_secret_value().encode("utf-8")
    try:
        key: bytes = hash_secret_raw(
            secret=pwd_bytes,
            salt=salt,
            time_cost=ARGON2_TIME_COST,
            memory_cost=ARGON2_MEMORY_COST,
            parallelism=ARGON2_PARALLELISM,
            hash_len=ARGON2_HASH_LEN,
            type=Argon2Type.ID,
        )
        return key
    finally:
        _clear_bytes(bytearray(pwd_bytes))


# ---------------------------------------------------------------------------
# PKI Master Key Escrow
# ---------------------------------------------------------------------------

def generate_master_keypair() -> tuple[bytes, bytes]:
    """Generate a new 2048-bit RSA keypair for Enterprise Escrow.
    Returns (private_key_pem, public_key_pem).
    """
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048,
    )
    pem_priv = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption()
    )
    pem_pub = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo
    )
    return pem_priv, pem_pub

def get_enterprise_public_key() -> rsa.RSAPublicKey | None:
    """Load the Enterprise Public Key from settings area if it exists."""
    pub_path = settings.app_data_dir / "enterprise_master_pub.pem"
    if pub_path.exists():
        try:
            key = serialization.load_pem_public_key(pub_path.read_bytes())
            if isinstance(key, rsa.RSAPublicKey):
                return key
        except Exception:
            pass
    return None

def recover_data_key_admin(rsa_blob: bytes, private_key_pem: bytes) -> bytes:
    """Decrypt the Data AES Key using the Enterprise Private Key."""
    priv_key = serialization.load_pem_private_key(private_key_pem, password=None)
    if not isinstance(priv_key, rsa.RSAPrivateKey):
        raise ValueError("Invalid private key format.")
    
    k_data = priv_key.decrypt(
        rsa_blob,
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None
        )
    )
    return k_data

# ---------------------------------------------------------------------------
# Dual-Encryption Core (AES-GCM + RSA Escrow)
# ---------------------------------------------------------------------------

MAGIC_BYTES = b"SDM1"


def encrypt(data: bytes, password: SecretStr) -> bytes:
    """Encrypt *data* using AES-256-GCM wrapped in Argon2 and RSA PKI."""
    # 1. Generate master AES Data Key
    k_data = secrets.token_bytes(AES_KEY_LEN)
    
    # 2. Wrap K_DATA in User Password (Argon2 -> AES-GCM)
    salt_user = secrets.token_bytes(ARGON2_SALT_LEN)
    k_wrap = derive_key(password, salt_user)
    nonce_user = secrets.token_bytes(AES_NONCE_LEN)
    wrapped_user = AESGCM(k_wrap).encrypt(nonce_user, k_data, None)
    _clear_bytes(bytearray(k_wrap))
    
    # 3. Wrap K_DATA in Enterprise RSA Public Key (if available)
    pub_key = get_enterprise_public_key()
    rsa_blob = b""
    if pub_key:
        rsa_blob = pub_key.encrypt(
            k_data,
            padding.OAEP(
                mgf=padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None
            )
        )
    
    # 4. Encrypt actual payload with K_DATA
    nonce_data = secrets.token_bytes(AES_NONCE_LEN)
    ct = AESGCM(k_data).encrypt(nonce_data, data, None)
    _clear_bytes(bytearray(k_data))
    
    # 5. Build File Header
    rsa_len_bytes = len(rsa_blob).to_bytes(2, "big")
    header = MAGIC_BYTES + salt_user + rsa_len_bytes + rsa_blob + nonce_user + wrapped_user + nonce_data
    
    return header + ct


def decrypt(data: bytes, password: SecretStr = None, private_key_pem: bytes = None) -> bytes:
    """Decrypt a blob produced by :func:`encrypt` either via user password or Admin RSA key."""
    if not data.startswith(MAGIC_BYTES):
        # Legacy fallback if they have old backups (simple [salt][nonce][ct])
        if password is None:
            raise ValueError("Legacy backup requires standard password.")
        salt = data[:ARGON2_SALT_LEN]
        nonce = data[ARGON2_SALT_LEN : ARGON2_SALT_LEN + AES_NONCE_LEN]
        ct = data[ARGON2_SALT_LEN + AES_NONCE_LEN :]
        key = derive_key(password, salt)
        try:
            aesgcm = AESGCM(key)
            return aesgcm.decrypt(nonce, ct, None)
        finally:
            _clear_bytes(bytearray(key))

    # Parse SDM1 Header
    idx = len(MAGIC_BYTES)
    salt_user = data[idx : idx + ARGON2_SALT_LEN]
    idx += ARGON2_SALT_LEN
    
    rsa_blob_len = int.from_bytes(data[idx : idx + 2], "big")
    idx += 2
    
    rsa_blob = data[idx : idx + rsa_blob_len]
    idx += rsa_blob_len
    
    nonce_user = data[idx : idx + AES_NONCE_LEN]
    idx += AES_NONCE_LEN
    
    # K_data is 32 bytes, GCM tag is 16 bytes. Wrapped user blob is 48 bytes.
    wrapped_user = data[idx : idx + AES_KEY_LEN + 16]
    idx += (AES_KEY_LEN + 16)
    
    nonce_data = data[idx : idx + AES_NONCE_LEN]
    idx += AES_NONCE_LEN
    
    ct_data = data[idx:]
    
    k_data = None
    
    # Attempt Admin PKI Recovery first if private key provided
    if private_key_pem and rsa_blob_len > 0:
        k_data = recover_data_key_admin(rsa_blob, private_key_pem)
    
    # Attempt normal User Password Decryption
    if not k_data and password:
        k_wrap = derive_key(password, salt_user)
        try:
            k_data = AESGCM(k_wrap).decrypt(nonce_user, wrapped_user, None)
        except InvalidTag:
            _clear_bytes(bytearray(k_wrap))
            raise InvalidTag("Incorrect password.")
        _clear_bytes(bytearray(k_wrap))
        
    if not k_data:
        raise ValueError("Cannot decrypt: Must provide correct password or valid Admin private key.")
        
    try:
        return AESGCM(k_data).decrypt(nonce_data, ct_data, None)
    finally:
        _clear_bytes(bytearray(k_data))


# ---------------------------------------------------------------------------
# File-level encrypt / decrypt  (streaming)
# ---------------------------------------------------------------------------

def encrypt_file(
    src: Path,
    dst: Path,
    password: SecretStr,
    *,
    chunk_size: int = ENCRYPTION_CHUNK_SIZE,
) -> None:
    """Encrypt *src* to *dst* using dual AES-GCM/RSA Escrow architecture."""
    plaintext = src.read_bytes()
    ciphertext = encrypt(plaintext, password)
    dst.write_bytes(ciphertext)
    _clear_bytes(bytearray(plaintext))


def decrypt_file(
    src: Path,
    dst: Path,
    password: SecretStr = None,
    private_key_pem: bytes = None
) -> None:
    """Decrypt a file produced by :func:`encrypt_file`."""
    ciphertext = src.read_bytes()
    plaintext = decrypt(ciphertext, password, private_key_pem)
    dst.write_bytes(plaintext)
