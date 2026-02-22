"""
Key Derivation and Management Module.

Implements:
- HKDF (HMAC-based Key Derivation Function)
- BLAKE2b-based KDF
- Hierarchical key derivation for session and per-packet keys
- Key rotation policies
- Key lifecycle management
"""

import os
import time
import struct
import hashlib
import hmac
from dataclasses import dataclass, field
from typing import Dict, Any, Optional, Tuple, List
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes


KDF_PARAMS = {
    "hkdf_sha256": {
        "name": "HKDF-SHA256",
        "hash_function": "SHA-256",
        "output_size": 32,
        "security_bits": 128,
        "standardization": "RFC 5869",
    },
    "blake2b_kdf": {
        "name": "BLAKE2b-KDF",
        "hash_function": "BLAKE2b",
        "output_size": 32,
        "security_bits": 128,
        "standardization": "RFC 7693",
    },
}


@dataclass
class DerivedKey:
    """A derived key with metadata."""
    key: bytes
    purpose: str
    derivation_time: float
    kdf_algorithm: str
    key_id: str
    parent_key_id: Optional[str] = None


@dataclass
class KeyRotationPolicy:
    """Key rotation policy parameters."""
    max_age_seconds: float = 3600.0      # 1 hour
    max_packets: int = 1_000_000         # 1M packets
    max_bytes: int = 1_073_741_824       # 1 GB
    emergency_rotation: bool = False


@dataclass
class SessionKeyState:
    """Tracks state of a session key."""
    key_id: str
    session_key: bytes
    creation_time: float
    packet_count: int = 0
    byte_count: int = 0
    rotation_policy: KeyRotationPolicy = field(default_factory=KeyRotationPolicy)
    is_active: bool = True
    nonce_counter: int = 0

    def needs_rotation(self) -> bool:
        """Check if key needs rotation based on policy."""
        if self.rotation_policy.emergency_rotation:
            return True
        age = time.time() - self.creation_time
        if age > self.rotation_policy.max_age_seconds:
            return True
        if self.packet_count >= self.rotation_policy.max_packets:
            return True
        if self.byte_count >= self.rotation_policy.max_bytes:
            return True
        return False

    def increment(self, packet_bytes: int):
        """Update counters after packet processing."""
        self.packet_count += 1
        self.byte_count += packet_bytes
        self.nonce_counter += 1


class KDFEngine:
    """Key Derivation Function engine."""

    def __init__(self, algorithm: str = "hkdf_sha256", resource_multiplier: float = 1.0):
        if algorithm not in KDF_PARAMS:
            raise ValueError(f"Unknown KDF: {algorithm}. Available: {list(KDF_PARAMS.keys())}")
        self.algorithm = algorithm
        self.params = KDF_PARAMS[algorithm]
        self.resource_multiplier = resource_multiplier

    def derive(self, master_key: bytes, info: bytes, salt: Optional[bytes] = None,
               length: int = 32) -> Tuple[bytes, float]:
        """
        Derive a key from master key material.
        
        Returns: (derived_key, derivation_time)
        """
        start = time.perf_counter()
        
        if salt is None:
            salt = b'\x00' * 32
        
        if self.algorithm == "hkdf_sha256":
            hkdf = HKDF(
                algorithm=hashes.SHA256(),
                length=length,
                salt=salt,
                info=info,
            )
            derived = hkdf.derive(master_key)
        elif self.algorithm == "blake2b_kdf":
            # BLAKE2b-based key derivation
            h = hashlib.blake2b(
                master_key,
                key=salt[:64] if len(salt) >= 64 else salt + b'\x00' * (64 - len(salt)),
                digest_size=length,
                person=info[:16] if len(info) >= 16 else info + b'\x00' * (16 - len(info)),
            )
            derived = h.digest()
        else:
            raise ValueError(f"Unsupported KDF: {self.algorithm}")
        
        derive_time = time.perf_counter() - start
        return derived, derive_time

    def get_params(self) -> Dict[str, Any]:
        return dict(self.params)

    @staticmethod
    def list_algorithms() -> list:
        return list(KDF_PARAMS.keys())


class KeyManager:
    """
    Hierarchical Key Management System.
    
    Key Hierarchy:
    Master Secret (from PQC exchange)
      └── Session Key (derived via KDF)
           ├── Encryption Sub-Key
           ├── Authentication Sub-Key
           └── Per-Packet Keys (derived with nonce/counter)
    """

    def __init__(self, kdf_algorithm: str = "hkdf_sha256",
                 rotation_policy: Optional[KeyRotationPolicy] = None,
                 resource_multiplier: float = 1.0):
        self.kdf = KDFEngine(kdf_algorithm, resource_multiplier)
        self.rotation_policy = rotation_policy or KeyRotationPolicy()
        self.sessions: Dict[str, SessionKeyState] = {}
        self._key_counter = 0
        self.resource_multiplier = resource_multiplier

    def _generate_key_id(self) -> str:
        self._key_counter += 1
        return f"key_{self._key_counter:06d}"

    def establish_session(self, shared_secret: bytes, 
                         session_id: str = None) -> SessionKeyState:
        """
        Establish a session from a PQC shared secret.
        Derives session key and sub-keys.
        """
        if session_id is None:
            session_id = self._generate_key_id()
        
        # Derive session master key from PQC shared secret
        session_key, _ = self.kdf.derive(
            shared_secret,
            info=b"session_master_key",
            salt=os.urandom(32)
        )
        
        state = SessionKeyState(
            key_id=session_id,
            session_key=session_key,
            creation_time=time.time(),
            rotation_policy=self.rotation_policy,
        )
        
        self.sessions[session_id] = state
        return state

    def derive_packet_key(self, session_id: str, packet_seq: int,
                          key_length: int = 32) -> DerivedKey:
        """
        Derive a unique per-packet key from the session key.
        """
        if session_id not in self.sessions:
            raise KeyError(f"Unknown session: {session_id}")
        
        session = self.sessions[session_id]
        
        # Check rotation
        if session.needs_rotation():
            self._rotate_key(session_id)
            session = self.sessions[session_id]
        
        info = b"packet_key_" + struct.pack(">Q", packet_seq)
        derived, derive_time = self.kdf.derive(
            session.session_key, info=info, length=key_length
        )
        
        key_id = f"{session_id}_pkt_{packet_seq}"
        return DerivedKey(
            key=derived,
            purpose="packet_encryption",
            derivation_time=derive_time,
            kdf_algorithm=self.kdf.algorithm,
            key_id=key_id,
            parent_key_id=session_id,
        )

    def derive_auth_key(self, session_id: str, key_length: int = 32) -> DerivedKey:
        """Derive authentication sub-key from session key."""
        if session_id not in self.sessions:
            raise KeyError(f"Unknown session: {session_id}")
        
        session = self.sessions[session_id]
        derived, derive_time = self.kdf.derive(
            session.session_key, info=b"authentication_key", length=key_length
        )
        
        key_id = f"{session_id}_auth"
        return DerivedKey(
            key=derived,
            purpose="authentication",
            derivation_time=derive_time,
            kdf_algorithm=self.kdf.algorithm,
            key_id=key_id,
            parent_key_id=session_id,
        )

    def _rotate_key(self, session_id: str):
        """Rotate a session key."""
        old_session = self.sessions[session_id]
        old_session.is_active = False
        
        # Derive new session key from old
        new_key, _ = self.kdf.derive(
            old_session.session_key,
            info=b"key_rotation_" + struct.pack(">Q", int(time.time())),
        )
        
        new_session = SessionKeyState(
            key_id=session_id,  # Keep same ID
            session_key=new_key,
            creation_time=time.time(),
            rotation_policy=old_session.rotation_policy,
        )
        
        self.sessions[session_id] = new_session

    def get_session_info(self, session_id: str) -> Dict[str, Any]:
        """Get session key state information."""
        if session_id not in self.sessions:
            raise KeyError(f"Unknown session: {session_id}")
        s = self.sessions[session_id]
        return {
            "key_id": s.key_id,
            "is_active": s.is_active,
            "packet_count": s.packet_count,
            "byte_count": s.byte_count,
            "age_seconds": time.time() - s.creation_time,
            "needs_rotation": s.needs_rotation(),
        }

    def close_session(self, session_id: str):
        """Close and clean up a session."""
        if session_id in self.sessions:
            self.sessions[session_id].is_active = False
            del self.sessions[session_id]


def benchmark_kdf(algorithm: str, iterations: int = 1000,
                  resource_multiplier: float = 1.0) -> Dict[str, Any]:
    """Benchmark KDF performance."""
    import numpy as np
    
    engine = KDFEngine(algorithm, resource_multiplier)
    master_key = os.urandom(32)
    
    times = []
    for i in range(iterations):
        info = struct.pack(">Q", i)
        _, derive_time = engine.derive(master_key, info)
        times.append(derive_time)
    
    return {
        "algorithm": algorithm,
        "algorithm_name": KDF_PARAMS[algorithm]["name"],
        "iterations": iterations,
        "mean_time": float(np.mean(times)),
        "std_time": float(np.std(times)),
        "p95_time": float(np.percentile(times, 95)),
        "p99_time": float(np.percentile(times, 99)),
        "min_time": float(np.min(times)),
        "max_time": float(np.max(times)),
        "resource_multiplier": resource_multiplier,
    }
