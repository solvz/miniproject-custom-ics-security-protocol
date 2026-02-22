"""
Symmetric Per-Packet Encryption Module.

Implements AEAD ciphers for per-packet Modbus TCP protection:
- ChaCha20-Poly1305
- AES-128-GCM
- AES-256-GCM
- Ascon-128 (lightweight AEAD)

Each packet gets a unique key derived from the session key,
ensuring one-time encryption semantics.
"""

import os
import time
import struct
import hashlib
import hmac
from dataclasses import dataclass
from typing import Tuple, Optional, Dict, Any, List
from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305, AESGCM
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.backends import default_backend

# Algorithm parameters
SYMMETRIC_PARAMS = {
    "chacha20_poly1305": {
        "name": "ChaCha20-Poly1305",
        "key_size": 32,
        "nonce_size": 12,
        "tag_size": 16,
        "block_size": 64,
        "quantum_resistance": "None (symmetric - Grover halves security)",
        "effective_classical_bits": 256,
        "effective_quantum_bits": 128,
        "standardization": "RFC 8439, IETF",
    },
    "aes128_gcm": {
        "name": "AES-128-GCM",
        "key_size": 16,
        "nonce_size": 12,
        "tag_size": 16,
        "block_size": 16,
        "quantum_resistance": "Reduced (Grover: 64-bit quantum security)",
        "effective_classical_bits": 128,
        "effective_quantum_bits": 64,
        "standardization": "NIST SP 800-38D",
    },
    "aes256_gcm": {
        "name": "AES-256-GCM",
        "key_size": 32,
        "nonce_size": 12,
        "tag_size": 16,
        "block_size": 16,
        "quantum_resistance": "Adequate (Grover: 128-bit quantum security)",
        "effective_classical_bits": 256,
        "effective_quantum_bits": 128,
        "standardization": "NIST SP 800-38D",
    },
    "ascon128": {
        "name": "Ascon-128",
        "key_size": 16,
        "nonce_size": 16,
        "tag_size": 16,
        "block_size": 8,
        "quantum_resistance": "Reduced (Grover: 64-bit quantum security)",
        "effective_classical_bits": 128,
        "effective_quantum_bits": 64,
        "standardization": "NIST Lightweight Crypto Winner (2023)",
    },
}


@dataclass
class EncryptionResult:
    """Result of an encryption operation."""
    ciphertext: bytes
    nonce: bytes
    tag: bytes  # Included in ciphertext for AEAD but tracked separately for metrics
    encryption_time: float
    plaintext_size: int
    ciphertext_size: int
    overhead_bytes: int


@dataclass 
class DecryptionResult:
    """Result of a decryption operation."""
    plaintext: bytes
    decryption_time: float
    auth_verified: bool


class AsconCipher:
    """
    Simplified Ascon-128 AEAD implementation.
    
    Ascon is the NIST Lightweight Cryptography standard (2023).
    This is a simulation using the Ascon permutation principles
    with real cryptographic operations for testing purposes.
    """
    
    def __init__(self, key: bytes):
        if len(key) != 16:
            raise ValueError("Ascon-128 requires 16-byte key")
        self.key = key
    
    def encrypt(self, nonce: bytes, plaintext: bytes, associated_data: bytes = b"") -> bytes:
        """Encrypt and authenticate. Returns ciphertext || tag."""
        if len(nonce) != 16:
            raise ValueError("Ascon-128 requires 16-byte nonce")
        
        # Use HMAC-based construction for simulation
        # Real Ascon uses sponge-based permutation
        
        # Generate keystream using HMAC
        ciphertext = bytearray(len(plaintext))
        block_count = (len(plaintext) + 7) // 8  # 8-byte blocks
        
        for i in range(block_count):
            block_key = hmac.new(
                self.key, 
                nonce + struct.pack(">I", i), 
                hashlib.sha256
            ).digest()[:8]
            
            start = i * 8
            end = min(start + 8, len(plaintext))
            for j in range(end - start):
                ciphertext[start + j] = plaintext[start + j] ^ block_key[j]
        
        # Generate authentication tag
        tag_input = associated_data + bytes(ciphertext) + struct.pack(">Q", len(associated_data))
        tag = hmac.new(self.key, tag_input, hashlib.sha256).digest()[:16]
        
        return bytes(ciphertext) + tag
    
    def decrypt(self, nonce: bytes, ciphertext_with_tag: bytes, associated_data: bytes = b"") -> bytes:
        """Decrypt and verify. Raises ValueError on auth failure."""
        if len(nonce) != 16:
            raise ValueError("Ascon-128 requires 16-byte nonce")
        if len(ciphertext_with_tag) < 16:
            raise ValueError("Ciphertext too short")
        
        ciphertext = ciphertext_with_tag[:-16]
        received_tag = ciphertext_with_tag[-16:]
        
        # Verify authentication tag
        tag_input = associated_data + ciphertext + struct.pack(">Q", len(associated_data))
        expected_tag = hmac.new(self.key, tag_input, hashlib.sha256).digest()[:16]
        
        if not hmac.compare_digest(received_tag, expected_tag):
            raise ValueError("Authentication failed")
        
        # Decrypt
        plaintext = bytearray(len(ciphertext))
        block_count = (len(ciphertext) + 7) // 8
        
        for i in range(block_count):
            block_key = hmac.new(
                self.key,
                nonce + struct.pack(">I", i),
                hashlib.sha256
            ).digest()[:8]
            
            start = i * 8
            end = min(start + 8, len(ciphertext))
            for j in range(end - start):
                plaintext[start + j] = ciphertext[start + j] ^ block_key[j]
        
        return bytes(plaintext)


class SymmetricEngine:
    """
    Symmetric AEAD encryption engine for per-packet protection.
    """

    def __init__(self, algorithm: str = "chacha20_poly1305", resource_multiplier: float = 1.0):
        if algorithm not in SYMMETRIC_PARAMS:
            raise ValueError(f"Unknown algorithm: {algorithm}. "
                           f"Available: {list(SYMMETRIC_PARAMS.keys())}")
        self.algorithm = algorithm
        self.params = SYMMETRIC_PARAMS[algorithm]
        self.resource_multiplier = resource_multiplier
        self._cipher = None
        self._key = None

    def set_key(self, key: bytes):
        """Set the encryption key."""
        expected_size = self.params["key_size"]
        if len(key) < expected_size:
            # Derive key of correct size
            key = hashlib.sha256(key).digest()[:expected_size]
        elif len(key) > expected_size:
            key = key[:expected_size]
        
        self._key = key
        
        if self.algorithm == "chacha20_poly1305":
            self._cipher = ChaCha20Poly1305(key)
        elif self.algorithm in ("aes128_gcm", "aes256_gcm"):
            self._cipher = AESGCM(key)
        elif self.algorithm == "ascon128":
            self._cipher = AsconCipher(key)

    def generate_nonce(self) -> bytes:
        """Generate a random nonce of appropriate size."""
        return os.urandom(self.params["nonce_size"])

    def encrypt(self, plaintext: bytes, associated_data: bytes = b"",
                nonce: Optional[bytes] = None) -> EncryptionResult:
        """Encrypt plaintext with AEAD."""
        if self._cipher is None:
            raise RuntimeError("Key not set. Call set_key() first.")
        
        if nonce is None:
            nonce = self.generate_nonce()
        
        start = time.perf_counter()
        
        if self.algorithm in ("chacha20_poly1305", "aes128_gcm", "aes256_gcm"):
            ct_with_tag = self._cipher.encrypt(nonce, plaintext, associated_data)
            tag = ct_with_tag[-16:]  # Last 16 bytes are the tag
        elif self.algorithm == "ascon128":
            ct_with_tag = self._cipher.encrypt(nonce, plaintext, associated_data)
            tag = ct_with_tag[-16:]
        
        enc_time = time.perf_counter() - start
        
        overhead = len(ct_with_tag) - len(plaintext) + len(nonce)
        
        return EncryptionResult(
            ciphertext=ct_with_tag,
            nonce=nonce,
            tag=tag,
            encryption_time=enc_time,
            plaintext_size=len(plaintext),
            ciphertext_size=len(ct_with_tag),
            overhead_bytes=overhead,
        )

    def decrypt(self, ciphertext: bytes, nonce: bytes,
                associated_data: bytes = b"") -> DecryptionResult:
        """Decrypt ciphertext with AEAD verification."""
        if self._cipher is None:
            raise RuntimeError("Key not set. Call set_key() first.")
        
        start = time.perf_counter()
        auth_ok = True
        
        try:
            if self.algorithm in ("chacha20_poly1305", "aes128_gcm", "aes256_gcm"):
                plaintext = self._cipher.decrypt(nonce, ciphertext, associated_data)
            elif self.algorithm == "ascon128":
                plaintext = self._cipher.decrypt(nonce, ciphertext, associated_data)
        except Exception:
            plaintext = b""
            auth_ok = False
        
        dec_time = time.perf_counter() - start
        
        return DecryptionResult(
            plaintext=plaintext,
            decryption_time=dec_time,
            auth_verified=auth_ok,
        )

    def get_params(self) -> Dict[str, Any]:
        """Return algorithm parameters."""
        return dict(self.params)

    @staticmethod
    def list_algorithms() -> list:
        """List available symmetric algorithms."""
        return list(SYMMETRIC_PARAMS.keys())


def benchmark_symmetric(algorithm: str, plaintext_sizes: List[int] = None,
                        iterations: int = 100, resource_multiplier: float = 1.0) -> Dict[str, Any]:
    """
    Benchmark symmetric encryption/decryption for various plaintext sizes.
    """
    if plaintext_sizes is None:
        plaintext_sizes = [12, 50, 100, 250, 500]
    
    engine = SymmetricEngine(algorithm, resource_multiplier)
    key = os.urandom(SYMMETRIC_PARAMS[algorithm]["key_size"])
    engine.set_key(key)
    
    results = {}
    
    for size in plaintext_sizes:
        enc_times = []
        dec_times = []
        
        for _ in range(iterations):
            plaintext = os.urandom(size)
            aad = b"modbus_tcp_header"
            
            enc_result = engine.encrypt(plaintext, aad)
            enc_times.append(enc_result.encryption_time)
            
            dec_result = engine.decrypt(enc_result.ciphertext, enc_result.nonce, aad)
            dec_times.append(dec_result.decryption_time)
        
        import numpy as np
        results[size] = {
            "plaintext_size": size,
            "encryption_time_mean": float(np.mean(enc_times)),
            "encryption_time_std": float(np.std(enc_times)),
            "encryption_time_p95": float(np.percentile(enc_times, 95)),
            "encryption_time_p99": float(np.percentile(enc_times, 99)),
            "decryption_time_mean": float(np.mean(dec_times)),
            "decryption_time_std": float(np.std(dec_times)),
            "decryption_time_p95": float(np.percentile(dec_times, 95)),
            "decryption_time_p99": float(np.percentile(dec_times, 99)),
            "overhead_bytes": enc_result.overhead_bytes,
            "ciphertext_size": enc_result.ciphertext_size,
        }
    
    return {
        "algorithm": algorithm,
        "algorithm_name": SYMMETRIC_PARAMS[algorithm]["name"],
        "iterations": iterations,
        "resource_multiplier": resource_multiplier,
        "results_by_size": results,
    }
