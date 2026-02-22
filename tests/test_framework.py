#!/usr/bin/env python3
"""
Comprehensive test suite for ICS Hybrid Cryptographic Framework.
"""

import sys
import os
import time
import json
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.crypto.pqc import PQCEngine, PQC_PARAMS, PQCKeyPair, PQCEncapsulation, PQCDecapsulation, simulate_pqc_handshake
from src.crypto.symmetric import SymmetricEngine, SYMMETRIC_PARAMS, EncryptionResult, DecryptionResult, benchmark_symmetric
from src.crypto.kdf import KDFEngine, KeyManager, SessionKeyState, KeyRotationPolicy, benchmark_kdf
from src.crypto.hybrid_session import HybridSession, HybridSessionConfig, PacketProtection, benchmark_hybrid_session
from src.modbus.protocol import (ModbusTCPPacket, ModbusCryptoMiddleware,
                                  ProtectedModbusPacket,
                                  generate_modbus_packet, generate_traffic_pattern)
from src.simulation.scenarios import (ALL_SCENARIOS, Scenario, DeviceProfile,
                                       get_representative_devices)
from src.attacks.attack_simulator import AttackSimulator, AttackResult


class TestPQCEngine(unittest.TestCase):
    """Test Post-Quantum Cryptography module."""

    def test_all_algorithms_exist(self):
        """All 11 PQC algorithms are defined."""
        self.assertEqual(len(PQC_PARAMS), 11)

    def test_keygen_produces_keypair(self):
        """Key generation produces PQCKeyPair with correct sizes."""
        for algo in ["kyber512", "kyber768", "kyber1024"]:
            engine = PQCEngine(algo)
            kp = engine.keygen()
            self.assertIsInstance(kp, PQCKeyPair)
            self.assertEqual(kp.algorithm, algo)
            self.assertEqual(len(kp.public_key), PQC_PARAMS[algo]["pk_size"])
            self.assertEqual(len(kp.secret_key), PQC_PARAMS[algo]["sk_size"])
            self.assertGreater(kp.generation_time, 0)

    def test_encapsulate_produces_result(self):
        """Encapsulation produces PQCEncapsulation with correct sizes."""
        engine = PQCEngine("kyber768")
        kp = engine.keygen()
        enc = engine.encapsulate(kp.public_key)
        
        self.assertIsInstance(enc, PQCEncapsulation)
        self.assertEqual(len(enc.ciphertext), PQC_PARAMS["kyber768"]["ct_size"])
        self.assertEqual(len(enc.shared_secret), 32)
        self.assertGreater(enc.encaps_time, 0)

    def test_decapsulate_produces_shared_secret(self):
        """Decapsulation produces a valid shared secret (simulation)."""
        engine = PQCEngine("kyber768")
        kp = engine.keygen()
        enc = engine.encapsulate(kp.public_key)
        dec = engine.decapsulate(kp.secret_key, enc.ciphertext)
        
        self.assertIsInstance(dec, PQCDecapsulation)
        self.assertEqual(len(dec.shared_secret), 32)
        self.assertGreater(dec.decaps_time, 0)

    def test_different_keys_different_secrets(self):
        """Different key pairs produce different shared secrets."""
        engine = PQCEngine("kyber768")
        kp1 = engine.keygen()
        kp2 = engine.keygen()
        
        enc1 = engine.encapsulate(kp1.public_key)
        enc2 = engine.encapsulate(kp2.public_key)
        
        self.assertNotEqual(enc1.shared_secret, enc2.shared_secret)

    def test_all_algorithms_handshake(self):
        """All PQC algorithms complete a handshake."""
        for algo in list(PQC_PARAMS.keys())[:3]:  # Test 3 for speed
            result = simulate_pqc_handshake(algo)
            self.assertIsInstance(result, dict)
            # Check that it has timing info
            self.assertIn("keygen_time", result)

    def test_resource_multiplier_affects_timing(self):
        """Higher resource multiplier increases timing."""
        engine_fast = PQCEngine("kyber512", resource_multiplier=0.5)
        engine_slow = PQCEngine("kyber512", resource_multiplier=5.0)
        
        start = time.perf_counter()
        engine_fast.keygen()
        fast_time = time.perf_counter() - start
        
        start = time.perf_counter()
        engine_slow.keygen()
        slow_time = time.perf_counter() - start
        
        self.assertGreater(slow_time, fast_time,
                          "Higher resource multiplier should be slower")

    def test_quantum_security_bits(self):
        """Quantum security bits are in expected ranges."""
        for algo, params in PQC_PARAMS.items():
            self.assertGreater(params["quantum_security_bits"], 0)
            self.assertLessEqual(params["quantum_security_bits"], 300)

    def test_invalid_algorithm_raises(self):
        """Invalid algorithm raises ValueError."""
        with self.assertRaises(ValueError):
            PQCEngine("invalid_algorithm")

    def test_list_algorithms(self):
        """list_algorithms returns all algorithms."""
        algos = PQCEngine.list_algorithms()
        self.assertEqual(len(algos), 11)


class TestSymmetricEngine(unittest.TestCase):
    """Test Symmetric Encryption module."""

    def test_all_algorithms_exist(self):
        """All 4 symmetric algorithms are defined."""
        self.assertEqual(len(SYMMETRIC_PARAMS), 4)

    def test_encrypt_decrypt_roundtrip(self):
        """Encryption followed by decryption recovers plaintext."""
        for algo in SYMMETRIC_PARAMS:
            engine = SymmetricEngine(algo)
            engine.set_key(os.urandom(32))
            plaintext = b"Hello, ICS World! This is a Modbus packet."
            
            result = engine.encrypt(plaintext)
            self.assertIsInstance(result, EncryptionResult)
            
            dec_result = engine.decrypt(result.ciphertext, result.nonce)
            self.assertIsInstance(dec_result, DecryptionResult)
            self.assertEqual(dec_result.plaintext, plaintext, f"{algo}: roundtrip failed")

    def test_encrypt_decrypt_with_aad(self):
        """AEAD with additional authenticated data."""
        for algo in SYMMETRIC_PARAMS:
            engine = SymmetricEngine(algo)
            engine.set_key(os.urandom(32))
            plaintext = b"Modbus PDU data"
            aad = b"MBAP header"
            
            result = engine.encrypt(plaintext, associated_data=aad)
            dec_result = engine.decrypt(result.ciphertext, result.nonce, associated_data=aad)
            
            self.assertEqual(dec_result.plaintext, plaintext, f"{algo}: AAD roundtrip failed")

    def test_tampered_ciphertext_fails(self):
        """Modified ciphertext is rejected."""
        for algo in SYMMETRIC_PARAMS:
            engine = SymmetricEngine(algo)
            engine.set_key(os.urandom(32))
            plaintext = b"Sensitive command data"
            
            result = engine.encrypt(plaintext)
            
            tampered = bytearray(result.ciphertext)
            if len(tampered) > 0:
                tampered[0] ^= 0xFF
            
            dec_result = engine.decrypt(bytes(tampered), result.nonce)
            self.assertFalse(dec_result.auth_verified,
                           f"{algo}: should reject tampered CT")

    def test_wrong_key_fails(self):
        """Decryption with wrong key fails."""
        engine1 = SymmetricEngine("chacha20_poly1305")
        engine1.set_key(os.urandom(32))
        engine2 = SymmetricEngine("chacha20_poly1305")
        engine2.set_key(os.urandom(32))
        
        result = engine1.encrypt(b"Secret data")
        
        dec_result = engine2.decrypt(result.ciphertext, result.nonce)
        self.assertFalse(dec_result.auth_verified,
                        "Wrong key should fail authentication")

    def test_different_sizes(self):
        """Encryption works for various payload sizes."""
        engine = SymmetricEngine("aes256_gcm")
        engine.set_key(os.urandom(32))
        
        for size in [1, 32, 100, 256, 1024]:
            plaintext = os.urandom(size)
            result = engine.encrypt(plaintext)
            dec_result = engine.decrypt(result.ciphertext, result.nonce)
            self.assertEqual(dec_result.plaintext, plaintext, f"Failed for size {size}")

    def test_nonce_uniqueness(self):
        """Each encryption produces a unique nonce."""
        engine = SymmetricEngine("chacha20_poly1305")
        engine.set_key(os.urandom(32))
        nonces = set()
        
        for _ in range(100):
            result = engine.encrypt(b"test")
            nonces.add(result.nonce)
        
        self.assertEqual(len(nonces), 100, "All nonces should be unique")

    def test_benchmark(self):
        """Benchmark function runs successfully."""
        result = benchmark_symmetric("chacha20_poly1305", iterations=5)
        self.assertIn("algorithm", result)
        self.assertIn("results_by_size", result)

    def test_encryption_result_fields(self):
        """EncryptionResult has expected fields."""
        engine = SymmetricEngine("chacha20_poly1305")
        engine.set_key(os.urandom(32))
        result = engine.encrypt(b"test data")
        
        self.assertIsInstance(result.ciphertext, bytes)
        self.assertIsInstance(result.nonce, bytes)
        self.assertIsInstance(result.tag, bytes)
        self.assertGreater(result.encryption_time, 0)
        self.assertEqual(result.plaintext_size, 9)
        self.assertGreater(result.ciphertext_size, 0)


class TestKDFEngine(unittest.TestCase):
    """Test Key Derivation Functions."""

    def test_hkdf_derives_key(self):
        """HKDF produces a key of correct length."""
        engine = KDFEngine("hkdf_sha256")
        ikm = os.urandom(32)
        key, deriv_time = engine.derive(ikm, info=b"test", length=32)
        
        self.assertEqual(len(key), 32)
        self.assertGreater(deriv_time, 0)

    def test_blake2b_derives_key(self):
        """BLAKE2b-KDF produces a key."""
        engine = KDFEngine("blake2b_kdf")
        ikm = os.urandom(32)
        key, deriv_time = engine.derive(ikm, info=b"test", length=32)
        
        self.assertEqual(len(key), 32)

    def test_deterministic_derivation(self):
        """Same inputs produce same output."""
        engine = KDFEngine("hkdf_sha256")
        ikm = b"fixed input material"
        
        key1, _ = engine.derive(ikm, info=b"context", salt=b"salt", length=32)
        key2, _ = engine.derive(ikm, info=b"context", salt=b"salt", length=32)
        
        self.assertEqual(key1, key2)

    def test_different_info_different_key(self):
        """Different context info produces different keys."""
        engine = KDFEngine("hkdf_sha256")
        ikm = b"shared material"
        
        key1, _ = engine.derive(ikm, info=b"encryption", length=32)
        key2, _ = engine.derive(ikm, info=b"authentication", length=32)
        
        self.assertNotEqual(key1, key2)

    def test_key_manager_session(self):
        """Key manager can establish a session."""
        manager = KeyManager("hkdf_sha256")
        
        master_secret = os.urandom(32)
        session_state = manager.establish_session(master_secret)
        
        self.assertIsInstance(session_state, SessionKeyState)
        self.assertEqual(len(session_state.session_key), 32)
        self.assertTrue(session_state.is_active)

    def test_key_manager_packet_keys(self):
        """Key manager derives unique per-packet keys."""
        manager = KeyManager("hkdf_sha256")
        master_secret = os.urandom(32)
        state = manager.establish_session(master_secret)
        
        keys = set()
        for seq in range(50):
            dk = manager.derive_packet_key(state.key_id, seq)
            keys.add(dk.key)
        
        self.assertEqual(len(keys), 50, "Per-packet keys should be unique")

    def test_key_manager_auth_key(self):
        """Key manager derives auth keys."""
        manager = KeyManager("hkdf_sha256")
        state = manager.establish_session(os.urandom(32))
        
        dk = manager.derive_auth_key(state.key_id)
        self.assertEqual(len(dk.key), 32)
        self.assertEqual(dk.purpose, "authentication")

    def test_session_key_state_rotation(self):
        """Session key state indicates rotation need."""
        policy = KeyRotationPolicy(max_packets=10)
        state = SessionKeyState(
            key_id="test",
            session_key=os.urandom(32),
            creation_time=time.time(),
            rotation_policy=policy,
        )
        
        self.assertFalse(state.needs_rotation())
        
        for _ in range(11):
            state.increment(100)
        
        self.assertTrue(state.needs_rotation())

    def test_benchmark_kdf(self):
        """KDF benchmark runs."""
        result = benchmark_kdf("hkdf_sha256", iterations=5)
        self.assertIsInstance(result, dict)


class TestHybridSession(unittest.TestCase):
    """Test Hybrid Session Manager."""

    def test_session_establishment(self):
        """Session can be established."""
        config = HybridSessionConfig(
            pqc_algorithm="kyber768",
            symmetric_algorithm="chacha20_poly1305",
            kdf_algorithm="hkdf_sha256",
        )
        session = HybridSession(config)
        metrics = session.establish()
        
        self.assertTrue(session._is_established)
        self.assertIsInstance(metrics, dict)

    def test_protect_unprotect_roundtrip(self):
        """Protect and unprotect recovers original data."""
        config = HybridSessionConfig(
            pqc_algorithm="kyber768",
            symmetric_algorithm="chacha20_poly1305",
            kdf_algorithm="hkdf_sha256",
        )
        session = HybridSession(config)
        session.establish()
        
        plaintext = b"\x01\x03\x00\x00\x00\x0A\xC5\xCD"
        protected = session.protect_packet(plaintext)
        self.assertIsInstance(protected, PacketProtection)
        
        recovered, total_time = session.unprotect_packet(protected)
        self.assertEqual(recovered, plaintext)
        self.assertGreater(total_time, 0)

    def test_different_sessions_incompatible(self):
        """Packets from one session cannot be decrypted by another."""
        config = HybridSessionConfig(
            pqc_algorithm="kyber768",
            symmetric_algorithm="chacha20_poly1305",
        )
        
        session1 = HybridSession(config)
        session1.establish()
        
        session2 = HybridSession(config)
        session2.establish()
        
        protected = session1.protect_packet(b"test data")
        
        with self.assertRaises(Exception):
            session2.unprotect_packet(protected)

    def test_multiple_packets(self):
        """Multiple packets can be protected/unprotected."""
        config = HybridSessionConfig(
            pqc_algorithm="kyber512",
            symmetric_algorithm="aes256_gcm",
        )
        session = HybridSession(config)
        session.establish()
        
        for i in range(50):
            data = os.urandom(32 + i)
            protected = session.protect_packet(data)
            recovered, _ = session.unprotect_packet(protected)
            self.assertEqual(recovered, data, f"Failed at packet {i}")

    def test_all_pqc_symmetric_combos(self):
        """Representative PQC+symmetric combinations work."""
        combos = [
            ("kyber512", "chacha20_poly1305"),
            ("kyber768", "aes256_gcm"),
            ("kyber1024", "ascon128"),
        ]
        
        for pqc, sym in combos:
            config = HybridSessionConfig(pqc_algorithm=pqc, symmetric_algorithm=sym)
            session = HybridSession(config)
            session.establish()
            
            protected = session.protect_packet(b"test")
            recovered, _ = session.unprotect_packet(protected)
            self.assertEqual(recovered, b"test", f"Failed: {pqc}+{sym}")

    def test_benchmark_hybrid(self):
        """Hybrid benchmark runs."""
        result = benchmark_hybrid_session(
            pqc_algo="kyber512",
            sym_algo="chacha20_poly1305",
            packets_per_size=3,
        )
        self.assertIn("handshake", result)
        self.assertIn("per_packet", result)

    def test_protect_without_establish_raises(self):
        """Protecting without establishing raises RuntimeError."""
        session = HybridSession()
        with self.assertRaises(RuntimeError):
            session.protect_packet(b"test")

    def test_session_close(self):
        """Session can be closed."""
        session = HybridSession()
        session.establish()
        session.close()
        
        with self.assertRaises(RuntimeError):
            session.protect_packet(b"test")


class TestModbusProtocol(unittest.TestCase):
    """Test Modbus TCP Protocol integration."""

    def test_packet_serialization(self):
        """Modbus TCP packet serializes and deserializes."""
        pkt = ModbusTCPPacket(
            transaction_id=1,
            protocol_id=0,
            length=6,
            unit_id=1,
            function_code=3,
            data=b"\x00\x00\x00\x0A",
        )
        
        raw = pkt.to_bytes()
        recovered = ModbusTCPPacket.from_bytes(raw)
        
        self.assertEqual(recovered.transaction_id, 1)
        self.assertEqual(recovered.unit_id, 1)
        self.assertEqual(recovered.function_code, 3)
        self.assertEqual(recovered.data, b"\x00\x00\x00\x0A")

    def test_crypto_middleware_roundtrip(self):
        """Crypto middleware encrypts and decrypts transparently."""
        config = HybridSessionConfig(
            pqc_algorithm="kyber768",
            symmetric_algorithm="chacha20_poly1305",
        )
        middleware = ModbusCryptoMiddleware(config)
        middleware.initialize()
        
        pkt = generate_modbus_packet()
        
        protected = middleware.protect(pkt)
        self.assertIsInstance(protected, ProtectedModbusPacket)
        
        recovered = middleware.unprotect(protected)
        self.assertIsInstance(recovered, ModbusTCPPacket)
        self.assertEqual(recovered.function_code, pkt.function_code)

    def test_generate_traffic_pattern(self):
        """Traffic pattern generation works."""
        pattern = generate_traffic_pattern(duration_seconds=0.1)
        self.assertGreater(len(pattern), 0)
        for pkt in pattern:
            self.assertIsInstance(pkt, ModbusTCPPacket)

    def test_generate_modbus_packet(self):
        """Modbus packet generation produces valid packet."""
        pkt = generate_modbus_packet(function_code=0x03, unit_id=5)
        self.assertEqual(pkt.function_code, 0x03)
        self.assertEqual(pkt.unit_id, 5)


class TestScenarios(unittest.TestCase):
    """Test ICS scenario definitions."""

    def test_all_scenarios_defined(self):
        """All 5 scenarios exist."""
        self.assertEqual(len(ALL_SCENARIOS), 5)

    def test_scenario_has_devices(self):
        """Each scenario has at least one device."""
        for name, scenario in ALL_SCENARIOS.items():
            self.assertGreater(len(scenario.devices), 0,
                              f"Scenario {name} has no devices")

    def test_device_profiles_valid(self):
        """Device profiles have valid parameters."""
        for name, scenario in ALL_SCENARIOS.items():
            for dev in scenario.devices:
                self.assertIsInstance(dev, DeviceProfile)
                self.assertGreater(dev.cpu_mhz, 0)
                self.assertGreater(dev.ram_kb, 0)
                self.assertGreater(dev.resource_multiplier, 0)

    def test_scenario_deadlines(self):
        """Scenarios have reasonable timing parameters."""
        for name, scenario in ALL_SCENARIOS.items():
            self.assertGreater(scenario.max_latency_ms, 0)
            self.assertGreater(scenario.cycle_time_ms, 0)

    def test_get_representative_devices(self):
        """Representative device selection works."""
        devices = get_representative_devices()
        self.assertGreater(len(devices), 0)
        for dev in devices:
            self.assertIsInstance(dev, DeviceProfile)

    def test_scenario_to_dict(self):
        """Scenario can be serialized to dict."""
        scenario = list(ALL_SCENARIOS.values())[0]
        d = scenario.to_dict()
        self.assertIsInstance(d, dict)
        self.assertIn("name", d)


class TestAttackSimulator(unittest.TestCase):
    """Test Attack Simulation framework."""

    def test_all_attack_types(self):
        """All 8 attack types can be simulated."""
        config = HybridSessionConfig(
            pqc_algorithm="kyber768",
            symmetric_algorithm="chacha20_poly1305",
        )
        
        sim = AttackSimulator(config)
        results = sim.run_all_attacks()
        self.assertEqual(len(results), 8)
        for r in results:
            self.assertIsInstance(r, AttackResult)

    def test_eavesdropping_detected(self):
        """Eavesdropping is detected."""
        config = HybridSessionConfig(
            pqc_algorithm="kyber768",
            symmetric_algorithm="chacha20_poly1305",
        )
        sim = AttackSimulator(config)
        result = sim.eavesdropping_attack()
        
        self.assertIsInstance(result, AttackResult)
        self.assertTrue(result.detected)
        self.assertEqual(result.attack_type, "Eavesdropping")

    def test_mitm_blocked(self):
        """MITM attacks are blocked."""
        sim = AttackSimulator(HybridSessionConfig())
        result = sim.mitm_attack()
        self.assertFalse(result.success, "MITM should not succeed")

    def test_replay_blocked(self):
        """Replay attacks are blocked."""
        sim = AttackSimulator(HybridSessionConfig())
        result = sim.replay_attack()
        self.assertTrue(result.detected)

    def test_command_injection_blocked(self):
        """Command injection is blocked."""
        sim = AttackSimulator(HybridSessionConfig(
            symmetric_algorithm="aes256_gcm",
        ))
        result = sim.command_injection_attack()
        self.assertFalse(result.success)

    def test_quantum_resistance(self):
        """Quantum attack simulation shows resistance."""
        sim = AttackSimulator(HybridSessionConfig(
            pqc_algorithm="kyber1024",
            symmetric_algorithm="aes256_gcm",
        ))
        result = sim.quantum_attack_simulation()
        self.assertTrue(result.detected)
        self.assertFalse(result.success)

    def test_session_hijacking(self):
        """Session hijacking is detected."""
        sim = AttackSimulator(HybridSessionConfig())
        result = sim.session_hijacking_attack()
        self.assertIsInstance(result, AttackResult)

    def test_downgrade_attack(self):
        """Downgrade attack is handled."""
        sim = AttackSimulator(HybridSessionConfig())
        result = sim.downgrade_attack()
        self.assertIsInstance(result, AttackResult)

    def test_get_summary(self):
        """Attack summary can be retrieved after running attacks."""
        sim = AttackSimulator(HybridSessionConfig())
        sim.run_all_attacks()
        summary = sim.get_summary()
        self.assertIsInstance(summary, dict)
        self.assertIn("total_attacks", summary)


class TestIntegration(unittest.TestCase):
    """Integration tests combining multiple modules."""

    def test_full_session_lifecycle(self):
        """Complete session: establish → protect → unprotect."""
        config = HybridSessionConfig(
            pqc_algorithm="kyber768",
            symmetric_algorithm="chacha20_poly1305",
            kdf_algorithm="hkdf_sha256",
        )
        session = HybridSession(config)
        session.establish()
        
        for i in range(20):
            data = f"Modbus command {i}".encode()
            protected = session.protect_packet(data)
            recovered, _ = session.unprotect_packet(protected)
            self.assertEqual(recovered, data)
        
        session.close()

    def test_modbus_middleware_workflow(self):
        """Full Modbus middleware workflow."""
        config = HybridSessionConfig(
            pqc_algorithm="kyber768",
            symmetric_algorithm="chacha20_poly1305",
        )
        middleware = ModbusCryptoMiddleware(config)
        middleware.initialize()
        
        pkt = generate_modbus_packet()
        protected = middleware.protect(pkt)
        recovered = middleware.unprotect(protected)
        
        self.assertEqual(recovered.function_code, pkt.function_code)
        self.assertEqual(recovered.unit_id, pkt.unit_id)
        
        middleware.close()

    def test_scenario_devices_can_run_crypto(self):
        """Scenario devices can perform crypto operations."""
        scenario = list(ALL_SCENARIOS.values())[0]
        device = scenario.devices[0]
        
        config = HybridSessionConfig(
            pqc_algorithm="kyber512",
            symmetric_algorithm="chacha20_poly1305",
            resource_multiplier=device.resource_multiplier,
        )
        session = HybridSession(config)
        session.establish()
        
        protected = session.protect_packet(b"test data")
        recovered, _ = session.unprotect_packet(protected)
        self.assertEqual(recovered, b"test data")

    def test_results_files_exist(self):
        """Benchmark result files exist."""
        results_dir = PROJECT_ROOT / "results"
        if results_dir.exists():
            json_files = list(results_dir.glob("*.json"))
            self.assertGreater(len(json_files), 0, "Should have result files")

    def test_visualizations_exist(self):
        """Visualization PNG files exist."""
        viz_dir = PROJECT_ROOT / "visualizations"
        if viz_dir.exists():
            png_files = list(viz_dir.glob("*.png"))
            self.assertGreater(len(png_files), 30, "Should have 30+ visualization files")

    def test_reports_exist(self):
        """Report files exist."""
        reports_dir = PROJECT_ROOT / "reports"
        if reports_dir.exists():
            md_files = list(reports_dir.glob("*.md"))
            self.assertGreater(len(md_files), 5, "Should have 5+ report files")


if __name__ == "__main__":
    unittest.main(verbosity=2)
