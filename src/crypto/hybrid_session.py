"""
Hybrid Cryptographic Session Manager.

Combines PQC session establishment with symmetric per-packet encryption.
This is the main entry point for the cryptographic framework.
"""

import os
import time
import struct
import hashlib
from dataclasses import dataclass
from typing import Dict, Any, Optional, List, Tuple

from .pqc import PQCEngine, PQC_PARAMS, simulate_pqc_handshake
from .symmetric import SymmetricEngine, SYMMETRIC_PARAMS
from .kdf import KeyManager, KDFEngine, KeyRotationPolicy, KDF_PARAMS


@dataclass
class HybridSessionConfig:
    """Configuration for a hybrid cryptographic session."""
    pqc_algorithm: str = "kyber768"
    symmetric_algorithm: str = "chacha20_poly1305"
    kdf_algorithm: str = "hkdf_sha256"
    resource_multiplier: float = 1.0
    key_rotation_seconds: float = 3600.0
    key_rotation_packets: int = 1_000_000


@dataclass
class PacketProtection:
    """Protected packet with metadata."""
    encrypted_payload: bytes
    nonce: bytes
    sequence_number: int
    session_id: str
    overhead_bytes: int
    encryption_time: float
    key_derivation_time: float
    total_time: float


class HybridSession:
    """
    A complete hybrid cryptographic session.
    
    Lifecycle:
    1. PQC handshake establishes shared secret
    2. Session key derived from shared secret via KDF
    3. Per-packet keys derived from session key
    4. Each packet encrypted with unique key using AEAD
    5. Key rotation when policy thresholds exceeded
    """

    def __init__(self, config: HybridSessionConfig = None):
        if config is None:
            config = HybridSessionConfig()
        
        self.config = config
        self.pqc = PQCEngine(config.pqc_algorithm, config.resource_multiplier)
        self.symmetric = SymmetricEngine(config.symmetric_algorithm, config.resource_multiplier)
        self.key_manager = KeyManager(
            kdf_algorithm=config.kdf_algorithm,
            rotation_policy=KeyRotationPolicy(
                max_age_seconds=config.key_rotation_seconds,
                max_packets=config.key_rotation_packets,
            ),
            resource_multiplier=config.resource_multiplier,
        )
        
        self.session_id: Optional[str] = None
        self.sequence_number: int = 0
        self.handshake_metrics: Dict[str, Any] = {}
        self._is_established = False

    def server_keygen(self) -> bytes:
        """Server generates key pair, returns public key."""
        self._server_keys = self.pqc.keygen()
        return self._server_keys.public_key

    def client_encapsulate(self, server_public_key: bytes) -> Tuple[bytes, bytes]:
        """Client encapsulates, returns (ciphertext, shared_secret)."""
        result = self.pqc.encapsulate(server_public_key)
        return result.ciphertext, result.shared_secret

    def server_decapsulate(self, ciphertext: bytes) -> bytes:
        """Server decapsulates, returns shared_secret."""
        result = self.pqc.decapsulate(self._server_keys.secret_key, ciphertext)
        return result.shared_secret

    def establish(self) -> Dict[str, Any]:
        """
        Perform complete session establishment (simulates both sides).
        Returns handshake metrics.
        """
        start = time.perf_counter()
        
        # Step 1: Server generates key pair
        t0 = time.perf_counter()
        server_keys = self.pqc.keygen()
        keygen_time = time.perf_counter() - t0
        
        # Step 2: Client encapsulates using server's public key
        t0 = time.perf_counter()
        encaps = self.pqc.encapsulate(server_keys.public_key)
        encaps_time = time.perf_counter() - t0
        
        # Step 3: Server decapsulates
        t0 = time.perf_counter()
        decaps = self.pqc.decapsulate(server_keys.secret_key, encaps.ciphertext)
        decaps_time = time.perf_counter() - t0
        
        # Step 4: Derive session key from shared secret
        t0 = time.perf_counter()
        session = self.key_manager.establish_session(encaps.shared_secret)
        self.session_id = session.key_id
        kdf_time = time.perf_counter() - t0
        
        # Step 5: Set up symmetric encryption with derived key
        self.symmetric.set_key(session.session_key)
        
        total_time = time.perf_counter() - start
        
        self._is_established = True
        self.sequence_number = 0
        
        pqc_params = PQC_PARAMS[self.config.pqc_algorithm]
        
        self.handshake_metrics = {
            "pqc_algorithm": self.config.pqc_algorithm,
            "symmetric_algorithm": self.config.symmetric_algorithm,
            "kdf_algorithm": self.config.kdf_algorithm,
            "keygen_time": keygen_time,
            "encaps_time": encaps_time,
            "decaps_time": decaps_time,
            "kdf_time": kdf_time,
            "total_handshake_time": total_time,
            "public_key_size": pqc_params["pk_size"],
            "ciphertext_size": pqc_params["ct_size"],
            "network_overhead_bytes": pqc_params["pk_size"] + pqc_params["ct_size"],
            "security_level": pqc_params["nist_level"],
            "resource_multiplier": self.config.resource_multiplier,
        }
        
        return self.handshake_metrics

    def protect_packet(self, plaintext: bytes, 
                       associated_data: bytes = b"") -> PacketProtection:
        """
        Encrypt a Modbus TCP packet with per-packet key derivation.
        """
        if not self._is_established:
            raise RuntimeError("Session not established. Call establish() first.")
        
        start = time.perf_counter()
        
        # Derive per-packet key
        t0 = time.perf_counter()
        pkt_key = self.key_manager.derive_packet_key(
            self.session_id, self.sequence_number
        )
        kdf_time = time.perf_counter() - t0
        
        # Set per-packet key and encrypt
        self.symmetric.set_key(pkt_key.key)
        
        # Include sequence number in AAD for replay protection
        full_aad = associated_data + struct.pack(">Q", self.sequence_number)
        
        t0 = time.perf_counter()
        enc_result = self.symmetric.encrypt(plaintext, full_aad)
        enc_time = time.perf_counter() - t0
        
        total_time = time.perf_counter() - start
        
        # Update session counters
        session = self.key_manager.sessions[self.session_id]
        session.increment(len(plaintext))
        
        seq = self.sequence_number
        self.sequence_number += 1
        
        return PacketProtection(
            encrypted_payload=enc_result.ciphertext,
            nonce=enc_result.nonce,
            sequence_number=seq,
            session_id=self.session_id,
            overhead_bytes=enc_result.overhead_bytes,
            encryption_time=enc_time,
            key_derivation_time=kdf_time,
            total_time=total_time,
        )

    def unprotect_packet(self, protected: PacketProtection,
                         associated_data: bytes = b"") -> Tuple[bytes, float]:
        """
        Decrypt a protected Modbus TCP packet.
        Returns (plaintext, total_time).
        """
        if not self._is_established:
            raise RuntimeError("Session not established.")
        
        start = time.perf_counter()
        
        # Derive the same per-packet key
        pkt_key = self.key_manager.derive_packet_key(
            self.session_id, protected.sequence_number
        )
        self.symmetric.set_key(pkt_key.key)
        
        full_aad = associated_data + struct.pack(">Q", protected.sequence_number)
        
        dec_result = self.symmetric.decrypt(
            protected.encrypted_payload, protected.nonce, full_aad
        )
        
        total_time = time.perf_counter() - start
        
        if not dec_result.auth_verified:
            raise ValueError("Packet authentication failed!")
        
        return dec_result.plaintext, total_time

    def close(self):
        """Close the session and clean up keys."""
        if self.session_id:
            self.key_manager.close_session(self.session_id)
        self._is_established = False


def benchmark_hybrid_session(
    pqc_algo: str, sym_algo: str, kdf_algo: str = "hkdf_sha256",
    packet_sizes: List[int] = None, packets_per_size: int = 100,
    resource_multiplier: float = 1.0
) -> Dict[str, Any]:
    """
    Comprehensive benchmark of a hybrid session.
    """
    import numpy as np
    
    if packet_sizes is None:
        packet_sizes = [12, 50, 100, 250, 500]
    
    config = HybridSessionConfig(
        pqc_algorithm=pqc_algo,
        symmetric_algorithm=sym_algo,
        kdf_algorithm=kdf_algo,
        resource_multiplier=resource_multiplier,
    )
    
    # Benchmark session establishment (multiple runs)
    handshake_times = []
    for _ in range(10):
        session = HybridSession(config)
        metrics = session.establish()
        handshake_times.append(metrics["total_handshake_time"])
        session.close()
    
    # Benchmark per-packet operations
    session = HybridSession(config)
    session.establish()
    
    packet_results = {}
    for size in packet_sizes:
        enc_times = []
        dec_times = []
        kdf_times = []
        total_protect_times = []
        total_unprotect_times = []
        
        for _ in range(packets_per_size):
            plaintext = os.urandom(size)
            aad = b"modbus_header"
            
            protected = session.protect_packet(plaintext, aad)
            enc_times.append(protected.encryption_time)
            kdf_times.append(protected.key_derivation_time)
            total_protect_times.append(protected.total_time)
            
            t0 = time.perf_counter()
            recovered, unprotect_time = session.unprotect_packet(protected, aad)
            total_unprotect_times.append(unprotect_time)
            dec_times.append(unprotect_time)
        
        packet_results[size] = {
            "encrypt_mean": float(np.mean(enc_times)),
            "encrypt_std": float(np.std(enc_times)),
            "encrypt_p95": float(np.percentile(enc_times, 95)),
            "encrypt_p99": float(np.percentile(enc_times, 99)),
            "decrypt_mean": float(np.mean(dec_times)),
            "decrypt_std": float(np.std(dec_times)),
            "decrypt_p95": float(np.percentile(dec_times, 95)),
            "decrypt_p99": float(np.percentile(dec_times, 99)),
            "kdf_mean": float(np.mean(kdf_times)),
            "total_protect_mean": float(np.mean(total_protect_times)),
            "total_unprotect_mean": float(np.mean(total_unprotect_times)),
            "overhead_bytes": protected.overhead_bytes,
        }
    
    session.close()
    
    return {
        "pqc_algorithm": pqc_algo,
        "symmetric_algorithm": sym_algo,
        "kdf_algorithm": kdf_algo,
        "resource_multiplier": resource_multiplier,
        "handshake": {
            "mean": float(np.mean(handshake_times)),
            "std": float(np.std(handshake_times)),
            "p95": float(np.percentile(handshake_times, 95)),
            "min": float(np.min(handshake_times)),
            "max": float(np.max(handshake_times)),
        },
        "per_packet": packet_results,
    }
