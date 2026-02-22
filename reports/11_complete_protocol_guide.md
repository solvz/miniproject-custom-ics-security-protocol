# Complete Protocol Guide — ICS Hybrid Cryptographic Framework

## 1. Introduction

This document explains the entire ICS Hybrid Cryptographic Framework from the ground up. It is written for someone with basic networking and programming knowledge who wants to understand how post-quantum cryptography is applied to protect Industrial Control System communications.

## 2. The Problem: Why ICS Needs Cryptography

### 2.1 What is an ICS?

An **Industrial Control System (ICS)** is a collection of hardware and software that monitors and controls physical processes. Examples include:

- **Water treatment plants** — controlling pumps, valves, and chemical dosing
- **Manufacturing lines** — coordinating robotic arms and conveyors
- **Power substations** — managing circuit breakers and transformers
- **Oil & gas pipelines** — monitoring pressure and flow across stations

These systems use specialized devices:

| Device Type | Role | Typical Specs | Example |
|------------|------|---------------|---------|
| **Sensor** | Measures physical values | 32 KB RAM, 50–100 MHz | Temperature probe |
| **Actuator** | Controls physical outputs | 32 KB RAM, 100 MHz | Valve motor |
| **RTU** | Remote data collection | 256 KB–2 MB RAM, 200–500 MHz | Pipeline station unit |
| **PLC** | Logic and control | 4–16 MB RAM, 600–1500 MHz | Robot arm controller |
| **HMI** | Operator interface | 8–16 MB RAM, 1500–2000 MHz | Touchscreen panel |
| **SCADA** | Central supervision | 16 MB+ RAM, 2000+ MHz | Control room server |

### 2.2 What is Modbus TCP?

**Modbus** is the most widely used industrial communication protocol (since 1979). **Modbus TCP** runs Modbus over standard TCP/IP networks.

A Modbus TCP packet looks like this:

```
┌──────────────────────────────────────────────────────┐
│                  Modbus TCP Packet                     │
├──────────────────────────┬───────────────────────────┤
│     MBAP Header (7B)     │       PDU (Variable)      │
├────┬────┬────┬───────────┼────────────┬──────────────┤
│TxID│Proto│ Len│ Unit ID   │ Func Code  │    Data      │
│ 2B │ 2B │ 2B │    1B     │    1B      │   Variable   │
└────┴────┴────┴───────────┴────────────┴──────────────┘
```

- **MBAP Header (7 bytes):** Transaction ID (2B) + Protocol ID (2B, always 0x0000) + Length (2B) + Unit ID (1B)
- **PDU (Protocol Data Unit):** Function Code (1B) + Data (variable)

**The problem:** Modbus TCP has **zero security**. No encryption, no authentication, no integrity checks. Anyone on the network can:

- **Read** all commands and sensor values (eavesdropping)
- **Modify** commands in transit (man-in-the-middle)
- **Replay** old commands (replay attack)
- **Inject** malicious commands (command injection)

### 2.3 The Quantum Threat

Current encryption (RSA, ECC) will be broken by quantum computers using **Shor's algorithm**. While large-scale quantum computers don't exist yet, the threat is real because of **"harvest now, decrypt later"** — adversaries can record encrypted traffic today and decrypt it once quantum computers arrive.

For ICS environments that operate for 20–30 years, this means data encrypted today could be compromised within the equipment's lifetime.

## 3. The Solution: Hybrid Post-Quantum Cryptography

Our framework adds a transparent cryptographic layer to Modbus TCP using three components:

### 3.1 Architecture Overview

```
┌──────────────────────────────────────────────────────────────────┐
│                     ICS Hybrid Crypto Framework                   │
│                                                                   │
│   ┌─────────────────────────────────────────────────────────┐    │
│   │                 Application Layer                        │    │
│   │              (Modbus TCP Commands)                       │    │
│   └──────────────────────┬──────────────────────────────────┘    │
│                          │                                        │
│   ┌──────────────────────▼──────────────────────────────────┐    │
│   │            Crypto Middleware Layer                        │    │
│   │                                                          │    │
│   │   ┌──────────┐  ┌──────────┐  ┌──────────┐              │    │
│   │   │   PQC    │  │ Symmetric│  │   KDF    │              │    │
│   │   │  Engine  │  │  Engine  │  │  Engine  │              │    │
│   │   │          │  │          │  │          │              │    │
│   │   │ Kyber    │  │ ChaCha20 │  │ HKDF     │              │    │
│   │   │ NTRU     │  │ AES-GCM  │  │ BLAKE2b  │              │    │
│   │   │ Saber    │  │ Ascon    │  │          │              │    │
│   │   │ FrodoKEM │  │          │  │          │              │    │
│   │   └────┬─────┘  └────┬─────┘  └────┬─────┘              │    │
│   │        │             │             │                     │    │
│   │   ┌────▼─────────────▼─────────────▼─────┐              │    │
│   │   │         Hybrid Session               │              │    │
│   │   │   (Combines all three engines)       │              │    │
│   │   └──────────────────────────────────────┘              │    │
│   │                                                          │    │
│   └──────────────────────┬──────────────────────────────────┘    │
│                          │                                        │
│   ┌──────────────────────▼──────────────────────────────────┐    │
│   │                 Transport Layer                           │    │
│   │               (TCP/IP Network)                           │    │
│   └─────────────────────────────────────────────────────────┘    │
└──────────────────────────────────────────────────────────────────┘
```

### 3.2 The Three Engines

#### Engine 1: Post-Quantum Key Exchange (PQC Engine)

**Purpose:** Securely establish a shared secret between two devices that is resistant to quantum computers.

**How it works (Key Encapsulation Mechanism — KEM):**

1. **Server generates a key pair** (public key + secret key)
2. **Server sends public key** to client
3. **Client encapsulates:** Uses public key to create a ciphertext and derive a shared secret
4. **Server decapsulates:** Uses secret key to recover the same shared secret from the ciphertext
5. **Both now share an identical secret** that no eavesdropper (even with a quantum computer) can determine

**Available algorithms (11 total):**

| Algorithm | Family | NIST Level | Public Key | Ciphertext | Quantum Security |
|-----------|--------|-----------|------------|------------|-----------------|
| Kyber-512 | Lattice (MLWE) | 1 | 800 B | 768 B | 118 bits |
| Kyber-768 | Lattice (MLWE) | 3 | 1184 B | 1088 B | 182 bits |
| Kyber-1024 | Lattice (MLWE) | 5 | 1568 B | 1568 B | 256 bits |
| NTRU-HPS-2048-509 | Lattice (NTRU) | 1 | 699 B | 699 B | 118 bits |
| NTRU-HPS-2048-677 | Lattice (NTRU) | 3 | 930 B | 930 B | 182 bits |
| NTRU-HRSS-701 | Lattice (NTRU) | 3 | 1138 B | 1138 B | 182 bits |
| LightSaber | Lattice (MLWR) | 1 | 672 B | 736 B | 118 bits |
| Saber | Lattice (MLWR) | 3 | 992 B | 1088 B | 182 bits |
| FireSaber | Lattice (MLWR) | 5 | 1312 B | 1472 B | 256 bits |
| FrodoKEM-640 | Lattice (LWE) | 1 | 9616 B | 9720 B | 150 bits |
| FrodoKEM-976 | Lattice (LWE) | 3 | 15632 B | 15744 B | 210 bits |

**Why Kyber-768 is the default:** It provides NIST Level 3 security (182 quantum bits) with compact key sizes (1184 B public key) and the fastest operations among Level 3 algorithms.

#### Engine 2: Symmetric Encryption (Symmetric Engine)

**Purpose:** Encrypt and authenticate every individual Modbus packet using the shared secret.

**How it works (AEAD — Authenticated Encryption with Associated Data):**

1. **Derive a per-packet key** from the session key (via KDF)
2. **Generate a unique nonce** (number-used-once, 12 bytes)
3. **Encrypt the PDU** — the Modbus function code and data become ciphertext
4. **Authenticate header** — the MBAP header is included as AAD (authenticated but not encrypted)
5. **Produce a tag** — 16-byte authentication tag proves data hasn't been tampered with

**Available algorithms (4 total):**

| Algorithm | Key Size | Nonce | Tag | Quantum Security | Standard |
|-----------|---------|-------|-----|-----------------|----------|
| ChaCha20-Poly1305 | 32 B | 12 B | 16 B | 128 bits | RFC 8439 |
| AES-128-GCM | 16 B | 12 B | 16 B | 64 bits | NIST SP 800-38D |
| AES-256-GCM | 32 B | 12 B | 16 B | 128 bits | NIST SP 800-38D |
| Ascon-128 | 16 B | 16 B | 16 B | 64 bits | NIST LWC (2023) |

**Why ChaCha20-Poly1305 is the default:** It runs in constant time (resistant to timing attacks), doesn't require AES hardware acceleration, and provides 128-bit quantum security.

#### Engine 3: Key Derivation (KDF Engine)

**Purpose:** Derive multiple cryptographic keys from a single shared secret, and manage key rotation.

**How it works:**

1. **Initial derivation:** PQC shared secret (32 bytes) → Session master key
2. **Per-packet derivation:** Session key + packet counter → Unique per-packet key
3. **Key rotation:** When any threshold is reached, a new key is derived:
   - **Time-based:** Every 3600 seconds (1 hour)
   - **Packet-based:** Every 1,000,000 packets
   - **Byte-based:** Every 1 GB of data

**Available algorithms (2 total):**

| Algorithm | Hash Function | Output | Security | Standard |
|-----------|--------------|--------|----------|----------|
| HKDF-SHA256 | SHA-256 | 32 B | 128 bits | RFC 5869 |
| BLAKE2b-KDF | BLAKE2b | 32 B | 128 bits | RFC 7693 |

## 4. Session Lifecycle

A complete cryptographic session follows these steps:

```
     CLIENT                                    SERVER
       │                                         │
       │         1. SERVER KEYGEN                 │
       │         ──────────────────►              │
       │         Server generates PQC key pair    │
       │                                         │
       │         2. PUBLIC KEY                    │
       │         ◄──────────────────              │
       │         Server sends public key          │
       │                                         │
       │         3. CLIENT ENCAPSULATE            │
       │         Client creates shared secret     │
       │         and ciphertext from pub key       │
       │                                         │
       │         4. CIPHERTEXT                    │
       │         ──────────────────►              │
       │         Client sends ciphertext          │
       │                                         │
       │         5. SERVER DECAPSULATE            │
       │         Server recovers shared secret    │
       │                                         │
       │   ═══ Both have identical shared secret ═══  │
       │                                         │
       │         6. KEY DERIVATION                │
       │         Both derive session key via KDF  │
       │                                         │
       │         7. PROTECTED PACKETS             │
       │         ◄─────────────────►              │
       │         Each packet encrypted with AEAD  │
       │         using per-packet derived keys     │
       │                                         │
       │         8. KEY ROTATION (periodic)        │
       │         New keys derived when thresholds  │
       │         are reached (time/packets/bytes)  │
       │                                         │
```

## 5. How Packet Protection Works

### 5.1 Protecting a Modbus Packet

When a Modbus command is sent through the framework:

```
ORIGINAL PACKET:
┌─────────────────────┬────────────────────┐
│  MBAP Header (7B)   │    PDU (variable)  │
│  [preserved as-is]  │  [to be encrypted] │
└─────────────────────┴────────────────────┘
                         │
                    ┌────▼─────────────────────────────┐
                    │  1. Extract PDU from packet       │
                    │  2. Use MBAP header as AAD        │
                    │  3. Derive per-packet key         │
                    │  4. Generate unique nonce          │
                    │  5. Encrypt PDU with AEAD          │
                    │  6. Attach auth tag + sequence #   │
                    └────┬─────────────────────────────┘
                         │
PROTECTED PACKET:
┌─────────────────────┬──────────────────────────────────────┐
│  MBAP Header (7B)   │  Encrypted PDU + Nonce + Tag + SeqNo │
│  [unchanged]        │  [ciphertext, unreadable]             │
└─────────────────────┴──────────────────────────────────────┘
```

**Key design decision:** The MBAP header is NOT encrypted — it's used as **Associated Data (AAD)**. This means:
- Network switches and routers can still route packets based on MBAP headers
- The header IS authenticated (tampering is detected), just not hidden
- Only the PDU (function code + data) is encrypted

### 5.2 Overhead Per Packet

Each protected packet adds:
- **Nonce:** 12 bytes (or 16 for Ascon)
- **Authentication Tag:** 16 bytes
- **Sequence Number:** 4 bytes

**Total overhead: 32 bytes per packet** — negligible compared to typical Modbus packet sizes (50–500 bytes).

## 6. Algorithm Selection Deep Dive

### 6.1 Why Lattice-Based Cryptography?

All 11 PQC algorithms in our framework are based on **lattice mathematics**. Lattice problems are:

- **Hard for quantum computers** — No known quantum speedup for lattice problems (unlike RSA/ECC which fall to Shor's algorithm)
- **Efficient** — Small key sizes and fast operations compared to other PQC families (code-based, hash-based, multivariate)
- **Well-studied** — Decades of cryptanalysis with no practical attacks found
- **NIST standardized** — Kyber (now ML-KEM) is the NIST FIPS 203 standard

### 6.2 Security Levels Explained

| Level | Meaning | Classical Equivalent | When to Use |
|-------|---------|---------------------|-------------|
| **1** | Minimum security | AES-128 | Low-risk sensors, non-critical devices |
| **3** | Standard security | AES-192 | **Recommended default** — PLCs, RTUs, most devices |
| **5** | Maximum security | AES-256 | Critical infrastructure, military-grade |

### 6.3 Choosing the Right Combination

For **constrained devices** (sensors, actuators < 100 MHz):
```
PQC: Kyber-512  |  Symmetric: Ascon-128  |  KDF: HKDF-SHA256
```

For **standard devices** (RTUs, PLCs 200–1500 MHz):
```
PQC: Kyber-768  |  Symmetric: ChaCha20-Poly1305  |  KDF: HKDF-SHA256
```

For **high-security devices** (SCADA, critical PLCs):
```
PQC: Kyber-1024  |  Symmetric: AES-256-GCM  |  KDF: BLAKE2b-KDF
```

## 7. Docker Testbed

The framework is validated using a Docker-based testbed with 13 containers that simulate real ICS devices:

| Tier | Examples | CPU Limit | Memory | Resource Multiplier |
|------|----------|-----------|--------|-------------------|
| Low | Sensors, Actuators | 0.05–0.10 CPU | 32 MB | 10–20x slower |
| Medium | RTUs | 0.30–0.50 CPU | 64–128 MB | 2–3x slower |
| High | PLCs, SCADA | 1.0–2.0 CPU | 256–512 MB | 0.5–1.0x (baseline) |

Each container runs benchmarks and writes results to a shared volume. Results are merged into `all_results.json` for analysis.

## 8. ICS Scenarios Tested

| Scenario | Deadline | Devices | Result |
|----------|----------|---------|--------|
| Water Treatment Plant | 200 ms | 12 devices (PLCs, RTUs, sensors) | 100% pass |
| Manufacturing Assembly Line | 100 ms | 17 devices (robot PLCs, conveyors) | 100% pass |
| Electrical Power Substation | 500 ms | 10 devices (breaker RTUs, sensors) | 100% pass |
| Oil & Gas Pipeline | 1000 ms | 18 devices (station RTUs, sensors) | 100% pass |
| Building Automation | 2000 ms | 23 devices (HVAC, lighting, access) | 100% pass |

## 9. Security Properties Achieved

```
┌───────────────────────────────────────────────────────┐
│              Security Properties Matrix                │
├────────────────────┬──────────┬───────────────────────┤
│ Property           │ Raw Modbus│ Hybrid Framework      │
├────────────────────┼──────────┼───────────────────────┤
│ Confidentiality    │    ✗     │  ✓ (256-bit AEAD)     │
│ Integrity          │    ✗     │  ✓ (16B auth tags)    │
│ Authentication     │    ✗     │  ✓ (PQC key exchange) │
│ Replay Protection  │    ✗     │  ✓ (Sequence numbers) │
│ Forward Secrecy    │    ✗     │  ✓ (Per-session PQC)  │
│ Quantum Resistance │    ✗     │  ✓ (NIST Level 1-5)   │
│ Key Rotation       │   N/A    │  ✓ (Time/pkt/byte)    │
│ Non-Repudiation    │    ✗     │  ✓ (Session binding)  │
└────────────────────┴──────────┴───────────────────────┘
```

## 10. File Structure

```
project/
├── src/
│   ├── crypto/
│   │   ├── pqc.py              # PQC Engine (11 algorithms)
│   │   ├── symmetric.py        # Symmetric Engine (4 algorithms)
│   │   ├── kdf.py              # KDF Engine (2 algorithms)
│   │   └── hybrid_session.py   # Hybrid Session (combines engines)
│   ├── modbus/
│   │   └── protocol.py         # Modbus TCP crypto middleware
│   ├── simulation/
│   │   └── scenarios.py        # 5 ICS scenario definitions
│   └── attacks/
│       └── attack_simulator.py # 8 attack type simulations
├── docker/
│   ├── Dockerfile              # Container image
│   ├── docker-compose.yml      # 13 service definitions
│   └── benchmark_runner.py     # CLI benchmark entry point
├── tests/
│   └── test_framework.py       # 61 tests (all passing)
├── reports/                    # Generated analysis reports
├── visualizations/             # 44 PNG benchmark charts
├── results/                    # JSON benchmark data
└── dashboard.py                # Interactive web dashboard
```

## 11. Glossary

| Term | Definition |
|------|-----------|
| **AEAD** | Authenticated Encryption with Associated Data — encrypts data AND verifies it wasn't modified |
| **AAD** | Associated Data — data that is authenticated but not encrypted (e.g., MBAP header) |
| **KEM** | Key Encapsulation Mechanism — method to establish shared secrets using public key cryptography |
| **KDF** | Key Derivation Function — derives multiple keys from a single secret |
| **MBAP** | Modbus Application Protocol header — the 7-byte routing header in Modbus TCP |
| **PDU** | Protocol Data Unit — the payload of a Modbus packet (function code + data) |
| **PQC** | Post-Quantum Cryptography — algorithms resistant to quantum computer attacks |
| **Nonce** | Number-Used-Once — ensures each encryption is unique even with the same key |
| **NIST Level** | Security strength category (1=AES-128, 3=AES-192, 5=AES-256 equivalent) |
| **Lattice** | Mathematical structure used in PQC; hard problems on lattices resist quantum attacks |
| **Shor's Algorithm** | Quantum algorithm that breaks RSA and ECC (but NOT lattice-based crypto) |
| **Grover's Algorithm** | Quantum algorithm that halves symmetric key strength (256-bit → 128-bit quantum) |
