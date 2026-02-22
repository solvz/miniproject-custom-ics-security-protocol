# ICS Hybrid Cryptographic Framework

A novel hybrid cryptographic framework for securing legacy Industrial Control Systems (ICS) using Modbus TCP protocol. Combines post-quantum cryptography (PQC) for session initialization with symmetric one-time encryption for per-packet data protection.

## Architecture

```
┌─────────────────────────────────────────────────────┐
│                  Application Layer                   │
│            (SCADA, HMI, Engineering WS)              │
├─────────────────────────────────────────────────────┤
│              Modbus TCP Protocol Layer                │
├─────────────────────────────────────────────────────┤
│         Hybrid Cryptographic Middleware               │
│  ┌───────────────┐  ┌──────────────────────────┐    │
│  │  PQC Session   │  │  Symmetric Per-Packet    │    │
│  │  Establishment │  │  Encryption (AEAD)       │    │
│  │  (Kyber/NTRU)  │  │  (ChaCha20/AES-GCM)     │    │
│  └───────┬───────┘  └──────────┬───────────────┘    │
│          │                     │                     │
│  ┌───────┴─────────────────────┴───────────────┐    │
│  │     Key Derivation & Management (HKDF)       │    │
│  └──────────────────────────────────────────────┘    │
├─────────────────────────────────────────────────────┤
│                  TCP/IP Transport                     │
└─────────────────────────────────────────────────────┘
```

## Quick Start

```bash
# Build the Docker testbed
cd docker && docker-compose build

# Run all benchmarks in resource-constrained containers
python3 run_benchmarks.py

# Generate visualizations
python3 generate_visualizations.py

# Launch interactive dashboard
python3 dashboard.py
```

## Project Structure

```
├── docker/                  # Docker testbed configuration
├── src/                     # Core framework source code
│   ├── crypto/              # Cryptographic modules
│   ├── modbus/              # Modbus TCP integration
│   ├── simulation/          # ICS network simulation
│   └── attacks/             # Attack simulation framework
├── benchmarks/              # Benchmark scripts
├── tests/                   # Test suite
├── reports/                 # Generated reports
├── visualizations/          # Generated charts
└── dashboard.py             # Interactive dashboard
```

## Tested Algorithms

### PQC (Session Establishment)
- CRYSTALS-Kyber (512, 768, 1024)
- NTRU-HPS, NTRU-HRSS
- Saber, LightSaber, FireSaber
- FrodoKEM (640, 976)

### Symmetric (Per-Packet)
- ChaCha20-Poly1305
- AES-128-GCM, AES-256-GCM
- Ascon-128 (lightweight AEAD)

### Key Derivation
- HKDF-SHA256
- BLAKE2b-KDF

## Scenarios Tested
1. Water Treatment Plant
2. Manufacturing Assembly Line
3. Electrical Power Substation
4. Oil & Gas Pipeline
5. Building Automation System
# miniproject-custom-ics-security-protocol
