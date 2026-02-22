"""
Modbus TCP Packet Handling and Cryptographic Integration.

Implements transparent interception and protection of Modbus TCP packets
while preserving protocol semantics.
"""

import struct
import time
import os
from dataclasses import dataclass
from typing import Optional, Dict, Any, Tuple, List

from ..crypto.hybrid_session import HybridSession, HybridSessionConfig, PacketProtection


# Modbus Function Codes
MODBUS_FC = {
    0x01: "Read Coils",
    0x02: "Read Discrete Inputs",
    0x03: "Read Holding Registers",
    0x04: "Read Input Registers",
    0x05: "Write Single Coil",
    0x06: "Write Single Register",
    0x0F: "Write Multiple Coils",
    0x10: "Write Multiple Registers",
    0x17: "Read/Write Multiple Registers",
    0x2B: "Read Device Identification",
    0x08: "Diagnostics",
}


@dataclass
class ModbusTCPPacket:
    """Represents a Modbus TCP/IP ADU (Application Data Unit)."""
    transaction_id: int      # 2 bytes
    protocol_id: int         # 2 bytes (always 0 for Modbus)
    length: int              # 2 bytes
    unit_id: int             # 1 byte
    function_code: int       # 1 byte
    data: bytes              # Variable length
    timestamp: float = 0.0

    def to_bytes(self) -> bytes:
        """Serialize to wire format."""
        pdu = struct.pack("B", self.function_code) + self.data
        header = struct.pack(">HHHB",
                           self.transaction_id,
                           self.protocol_id,
                           len(pdu) + 1,  # length includes unit_id
                           self.unit_id)
        return header + pdu

    @classmethod
    def from_bytes(cls, raw: bytes) -> 'ModbusTCPPacket':
        """Deserialize from wire format."""
        if len(raw) < 8:
            raise ValueError("Packet too short")
        
        trans_id, proto_id, length, unit_id = struct.unpack(">HHHB", raw[:7])
        fc = raw[7]
        data = raw[8:]
        
        return cls(
            transaction_id=trans_id,
            protocol_id=proto_id,
            length=length,
            unit_id=unit_id,
            function_code=fc,
            data=data,
            timestamp=time.time(),
        )

    @property
    def size(self) -> int:
        return len(self.to_bytes())

    @property
    def function_name(self) -> str:
        return MODBUS_FC.get(self.function_code, f"Unknown(0x{self.function_code:02x})")


@dataclass
class ProtectedModbusPacket:
    """A Modbus packet with cryptographic protection."""
    original_header: bytes       # Preserved MBAP header (7 bytes)
    protected_pdu: bytes         # Encrypted PDU
    nonce: bytes
    sequence_number: int
    session_id: str
    protection_time: float
    original_size: int
    protected_size: int


class ModbusCryptoMiddleware:
    """
    Transparent cryptographic middleware for Modbus TCP.
    
    Sits between the Modbus application layer and TCP transport,
    encrypting PDUs while preserving MBAP headers for routing.
    """

    def __init__(self, config: HybridSessionConfig = None):
        self.config = config or HybridSessionConfig()
        self.session = HybridSession(self.config)
        self._is_ready = False
        self.stats = {
            "packets_protected": 0,
            "packets_unprotected": 0,
            "bytes_protected": 0,
            "total_overhead_bytes": 0,
            "protection_times": [],
            "unprotection_times": [],
        }

    def initialize(self) -> Dict[str, Any]:
        """Perform PQC handshake and establish session."""
        metrics = self.session.establish()
        self._is_ready = True
        return metrics

    def protect(self, packet: ModbusTCPPacket) -> ProtectedModbusPacket:
        """Encrypt a Modbus TCP packet."""
        if not self._is_ready:
            raise RuntimeError("Middleware not initialized")
        
        raw = packet.to_bytes()
        header = raw[:7]   # MBAP header (preserved for routing)
        pdu = raw[7:]      # PDU (encrypted)
        
        # Use MBAP header as Associated Data for AEAD
        aad = header
        
        result = self.session.protect_packet(pdu, aad)
        
        self.stats["packets_protected"] += 1
        self.stats["bytes_protected"] += len(pdu)
        self.stats["total_overhead_bytes"] += result.overhead_bytes
        self.stats["protection_times"].append(result.total_time)
        
        protected_size = len(header) + len(result.encrypted_payload) + len(result.nonce)
        
        return ProtectedModbusPacket(
            original_header=header,
            protected_pdu=result.encrypted_payload,
            nonce=result.nonce,
            sequence_number=result.sequence_number,
            session_id=result.session_id,
            protection_time=result.total_time,
            original_size=len(raw),
            protected_size=protected_size,
        )

    def unprotect(self, protected: ProtectedModbusPacket) -> ModbusTCPPacket:
        """Decrypt a protected Modbus TCP packet."""
        if not self._is_ready:
            raise RuntimeError("Middleware not initialized")
        
        start = time.perf_counter()
        
        # Create a PacketProtection object for the hybrid session
        pkt_protection = PacketProtection(
            encrypted_payload=protected.protected_pdu,
            nonce=protected.nonce,
            sequence_number=protected.sequence_number,
            session_id=protected.session_id,
            overhead_bytes=0,
            encryption_time=0,
            key_derivation_time=0,
            total_time=0,
        )
        
        aad = protected.original_header
        pdu, _ = self.session.unprotect_packet(pkt_protection, aad)
        
        total_time = time.perf_counter() - start
        
        # Reconstruct Modbus packet
        raw = protected.original_header + pdu
        packet = ModbusTCPPacket.from_bytes(raw)
        
        self.stats["packets_unprotected"] += 1
        self.stats["unprotection_times"].append(total_time)
        
        return packet

    def close(self):
        """Close the session."""
        self.session.close()
        self._is_ready = False

    def get_stats(self) -> Dict[str, Any]:
        """Get middleware statistics."""
        import numpy as np
        pt = self.stats["protection_times"]
        ut = self.stats["unprotection_times"]
        
        stats = {
            "packets_protected": self.stats["packets_protected"],
            "packets_unprotected": self.stats["packets_unprotected"],
            "bytes_protected": self.stats["bytes_protected"],
            "total_overhead_bytes": self.stats["total_overhead_bytes"],
        }
        
        if pt:
            stats["protection_time_mean"] = float(np.mean(pt))
            stats["protection_time_p95"] = float(np.percentile(pt, 95))
            stats["protection_time_p99"] = float(np.percentile(pt, 99))
        if ut:
            stats["unprotection_time_mean"] = float(np.mean(ut))
            stats["unprotection_time_p95"] = float(np.percentile(ut, 95))
            stats["unprotection_time_p99"] = float(np.percentile(ut, 99))
        
        return stats


def generate_modbus_packet(
    function_code: int = 0x03,
    unit_id: int = 1,
    data_size: int = 10,
    transaction_id: int = None,
) -> ModbusTCPPacket:
    """Generate a realistic Modbus TCP packet."""
    if transaction_id is None:
        transaction_id = int.from_bytes(os.urandom(2), "big")
    
    if function_code == 0x03:  # Read Holding Registers
        # Request: start_addr (2) + quantity (2)
        data = struct.pack(">HH", 0, data_size)
    elif function_code == 0x10:  # Write Multiple Registers
        byte_count = data_size * 2
        data = struct.pack(">HHB", 0, data_size, byte_count) + os.urandom(byte_count)
    elif function_code == 0x01:  # Read Coils
        data = struct.pack(">HH", 0, data_size)
    elif function_code == 0x05:  # Write Single Coil
        data = struct.pack(">HH", 0, 0xFF00)
    else:
        data = os.urandom(data_size)
    
    return ModbusTCPPacket(
        transaction_id=transaction_id,
        protocol_id=0,
        length=len(data) + 2,
        unit_id=unit_id,
        function_code=function_code,
        data=data,
        timestamp=time.time(),
    )


def generate_traffic_pattern(
    pattern: str = "periodic",
    duration_seconds: float = 1.0,
    interval_ms: float = 100.0,
    device_count: int = 5,
) -> List[ModbusTCPPacket]:
    """Generate a list of Modbus packets following a traffic pattern."""
    packets = []
    num_packets = int(duration_seconds * 1000 / interval_ms) * device_count
    
    fc_distribution = {
        "periodic": [0x03, 0x03, 0x03, 0x04, 0x01],  # Mostly reads
        "event_driven": [0x05, 0x06, 0x03, 0x10, 0x03],
        "bulk_transfer": [0x10, 0x10, 0x10, 0x03, 0x03],
        "mixed": [0x03, 0x04, 0x05, 0x06, 0x10, 0x01],
    }
    
    fcs = fc_distribution.get(pattern, fc_distribution["periodic"])
    
    for i in range(num_packets):
        fc = fcs[i % len(fcs)]
        uid = (i % device_count) + 1
        
        if pattern == "bulk_transfer":
            data_size = 50 + (i % 100)
        elif pattern == "mixed":
            data_size = [4, 10, 1, 1, 20, 8][i % 6]
        else:
            data_size = 10
        
        pkt = generate_modbus_packet(fc, uid, data_size, i + 1)
        packets.append(pkt)
    
    return packets
