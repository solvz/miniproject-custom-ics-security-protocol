# Implementation Guide

## 1. Quick Start

```bash
# Clone and install
cd ics-hybrid-crypto
pip install -r requirements.txt

# Run full Docker testbed
python run_benchmarks.py

# Generate visualizations
python generate_visualizations.py

# Launch interactive dashboard
python dashboard.py
```

## 2. Architecture

![01_system_architecture](../visualizations/01_system_architecture.png)

### 2.1 Module Structure

```
src/
├── crypto/
│   ├── pqc.py              # Post-quantum KEM operations
│   ├── symmetric.py         # AEAD symmetric ciphers
│   ├── kdf.py              # Key derivation functions
│   └── hybrid_session.py    # Combined session manager
├── modbus/
│   └── protocol.py          # Modbus TCP integration
├── simulation/
│   └── scenarios.py         # ICS scenario definitions
└── attacks/
    └── attack_simulator.py  # 8 attack type simulations
```

### 2.2 Key Classes

| Class | Module | Purpose |
|-------|--------|---------|
| `PQCEngine` | `crypto.pqc` | PQC key generation, encapsulation, decapsulation |
| `SymmetricEngine` | `crypto.symmetric` | AEAD encrypt/decrypt operations |
| `KDFEngine` | `crypto.kdf` | Key derivation (HKDF, BLAKE2b) |
| `KeyManager` | `crypto.kdf` | Hierarchical key management |
| `HybridSession` | `crypto.hybrid_session` | Combined session lifecycle |
| `ModbusCryptoMiddleware` | `modbus.protocol` | Transparent Modbus encryption |
| `AttackSimulator` | `attacks.attack_simulator` | Attack simulation framework |

## 3. Usage Examples

### 3.1 Basic Session Establishment

```python
from src.crypto.hybrid_session import HybridSession, HybridSessionConfig

config = HybridSessionConfig(
    pqc_algorithm="kyber768",
    symmetric_algorithm="chacha20_poly1305",
    kdf_algorithm="hkdf_sha256",
)

session = HybridSession(config)
session.establish()

# Encrypt a packet
plaintext = b"\x01\x03\x00\x00\x00\x0A\xC5\xCD"
protected = session.protect_packet(plaintext)

# Decrypt
recovered = session.unprotect_packet(protected)
assert recovered == plaintext
```

### 3.2 Modbus TCP Integration

```python
from src.modbus.protocol import ModbusCryptoMiddleware

middleware = ModbusCryptoMiddleware(
    pqc_algorithm="kyber768",
    symmetric_algorithm="chacha20_poly1305",
)
middleware.session.establish()

# Protect a Modbus packet (preserves MBAP header)
raw_packet = bytes.fromhex("0001000000060103000000A")
protected = middleware.protect(raw_packet)
```

### 3.3 Running Scenario Benchmarks

```python
from src.simulation.scenarios import ALL_SCENARIOS
from src.crypto.hybrid_session import benchmark_hybrid_session

for name, scenario in ALL_SCENARIOS.items():
    print(f"Scenario: {name} (deadline: {scenario.deadline_ms}ms)")
    for device in scenario.devices:
        results = benchmark_hybrid_session(
            pqc_algorithm="kyber768",
            symmetric_algorithm="chacha20_poly1305",
            resource_multiplier=device.resource_multiplier,
        )
```

## 4. Docker Testbed

### 4.1 Building

```bash
docker compose -f docker/docker-compose.yml build
```

### 4.2 Running Individual Services

```bash
# Run only SCADA-tier benchmark
docker compose -f docker/docker-compose.yml run device-scada-high
```

### 4.3 Resource Constraints

The Docker Compose file enforces resource limits via `deploy.resources.limits`:
- CPU: `cpus` field (e.g., 0.05 for sensor, 2.0 for SCADA)
- Memory: `memory` field (e.g., 32m for sensor, 512m for SCADA)

## 5. Algorithm Selection Guide

![37_decision_tree](../visualizations/37_decision_tree.png)

![44_scenario_recommendation](../visualizations/44_scenario_recommendation.png)

## 6. Configuration Options

### 6.1 PQC Algorithms
| ID | Algorithm | NIST Level | Notes |
|----|-----------|------------|-------|
| `kyber512` | Kyber-512 | 1 | Fastest, lowest security |
| `kyber768` | Kyber-768 | 3 | **Recommended default** |
| `kyber1024` | Kyber-1024 | 5 | Maximum security |
| `ntru_hps2048509` | NTRU HPS-2048-509 | 1 | Patent-free alternative |
| `lightsaber` | LightSaber | 1 | Lattice-based, fast |
| `frodokem640` | FrodoKEM-640 | 1 | Conservative, larger keys |

### 6.2 Symmetric Ciphers
| ID | Algorithm | Key Size | Notes |
|----|-----------|----------|-------|
| `chacha20_poly1305` | ChaCha20-Poly1305 | 256-bit | **Recommended default** |
| `aes128_gcm` | AES-128-GCM | 128-bit | Hardware accelerated |
| `aes256_gcm` | AES-256-GCM | 256-bit | Highest classical security |
| `ascon128` | Ascon-128 | 128-bit | Lightweight, NIST LWC winner |

### 6.3 KDF Algorithms
| ID | Algorithm | Notes |
|----|-----------|-------|
| `hkdf_sha256` | HKDF-SHA256 | **Recommended**, standard |
| `blake2b_kdf` | BLAKE2b-KDF | Faster on software-only platforms |

---

*See README.md for full project documentation.*
