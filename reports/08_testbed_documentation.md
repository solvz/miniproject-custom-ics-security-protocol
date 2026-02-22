# Distributed Docker Testbed — Complete Documentation

## 1. Overview

The ICS Hybrid Cryptographic Framework uses a Docker-based distributed testbed to benchmark cryptographic operations under realistic Industrial Control System (ICS) resource constraints. Each Docker container simulates a specific class of ICS device by enforcing CPU and memory limits that mirror real-world hardware.

## 2. Architecture

The testbed consists of **13 Docker services** organized into 4 categories, all connected via a private bridge network (`172.28.0.0/16`). Each service runs the same benchmark image but with different resource constraints and operational modes.

```
┌─────────────────────────────────────────────────────────────┐
│                    Docker Testbed Network                     │
│                    (172.28.0.0/16)                           │
│                                                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐       │
│  │  sensor-low   │  │ actuator-low │  │  rtu-medium  │       │
│  │  0.05 CPU     │  │  0.10 CPU    │  │  0.30 CPU    │       │
│  │  32 MB RAM    │  │  32 MB RAM   │  │  64 MB RAM   │       │
│  └──────────────┘  └──────────────┘  └──────────────┘       │
│                                                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐       │
│  │ rtu-medium-2 │  │  plc-high    │  │  scada-high  │       │
│  │  0.50 CPU    │  │  1.0 CPU     │  │  2.0 CPU     │       │
│  │  128 MB RAM  │  │  256 MB RAM  │  │  512 MB RAM  │       │
│  └──────────────┘  └──────────────┘  └──────────────┘       │
│                                                              │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐       │
│  │ scenario │ │ scenario │ │ scenario │ │ scenario │       │
│  │  water   │ │ manufact │ │  power   │ │ pipeline │       │
│  │ 1.0 CPU  │ │ 1.0 CPU  │ │ 1.0 CPU  │ │ 1.0 CPU  │       │
│  │ 256 MB   │ │ 256 MB   │ │ 256 MB   │ │ 256 MB   │       │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘       │
│                                                              │
│  ┌──────────┐  ┌──────────────┐  ┌──────────────┐           │
│  │ scenario │  │ determinism  │  │   attacks    │           │
│  │ building │  │   analysis   │  │  simulation  │           │
│  │ 1.0 CPU  │  │   1.0 CPU    │  │   1.0 CPU    │           │
│  │ 256 MB   │  │   256 MB     │  │   256 MB     │           │
│  └──────────┘  └──────────────┘  └──────────────┘           │
└─────────────────────────────────────────────────────────────┘
```

## 3. Device Tier Specifications

### 3.1 Low-Resource Devices (Legacy Sensors/Actuators)

These containers simulate the most constrained ICS devices — legacy sensors and actuators with minimal computational power.

| Service | Container Name | CPU Limit | CPU Reserved | Memory Limit | Memory Reserved | Resource Multiplier | Iterations |
|---------|---------------|-----------|-------------|-------------|----------------|-------------------|-----------|
| device-sensor-low | ics-sensor-low | 0.05 | 0.02 | 32 MB | 16 MB | 20.0x | 10 |
| device-actuator-low | ics-actuator-low | 0.10 | 0.05 | 32 MB | 16 MB | 10.0x | 10 |

**Real-world equivalents:** Temperature sensors (32 KB RAM, 50 MHz), pressure transducers, simple actuators

### 3.2 Medium-Resource Devices (Modern RTUs)

These simulate Remote Terminal Units (RTUs) with moderate processing capability.

| Service | Container Name | CPU Limit | CPU Reserved | Memory Limit | Memory Reserved | Resource Multiplier | Iterations |
|---------|---------------|-----------|-------------|-------------|----------------|-------------------|-----------|
| device-rtu-medium | ics-rtu-medium | 0.30 | 0.10 | 64 MB | 32 MB | 3.0x | 15 |
| device-rtu-medium-2 | ics-rtu-medium-2 | 0.50 | 0.20 | 128 MB | 64 MB | 2.0x | 15 |

**Real-world equivalents:** RTUs (256 KB–2 MB RAM, 200–500 MHz), field controllers

### 3.3 High-Resource Devices (PLCs, SCADA)

These simulate powerful industrial controllers and SCADA servers.

| Service | Container Name | CPU Limit | CPU Reserved | Memory Limit | Memory Reserved | Resource Multiplier | Iterations |
|---------|---------------|-----------|-------------|-------------|----------------|-------------------|-----------|
| device-plc-high | ics-plc-high | 1.0 | 0.50 | 256 MB | 128 MB | 1.0x | 20 |
| device-scada-high | ics-scada-high | 2.0 | 1.0 | 512 MB | 256 MB | 0.5x | 20 |

**Real-world equivalents:** PLCs (4–16 MB RAM, 1–2 GHz), SCADA servers, HMI stations

## 4. Benchmark Modes

Each container runs in one of four modes:

### 4.1 Full Mode (`--mode full`)
Runs the complete benchmark suite: PQC key exchange, symmetric encryption, hybrid session establishment, and packet protection. Used by the 6 device-tier containers.

### 4.2 Scenario Mode (`--mode scenario`)
Simulates a complete ICS scenario with multiple virtual devices, each with specific CPU/RAM profiles. Tests all algorithm combinations against the scenario's deadline. Used by the 5 scenario containers.

### 4.3 Determinism Mode (`--mode determinism`)
Runs 50 iterations of each algorithm combination to measure timing variability, jitter, and worst-case execution times. Critical for real-time guarantee analysis.

### 4.4 Attacks Mode (`--mode attacks`)
Simulates 8 types of attacks against the cryptographic framework, measuring detection rates, response times, and security posture. Tests: eavesdropping, MITM, replay, command injection, session hijacking, downgrade, quantum, and insider threats.

## 5. Scenario Containers

Each scenario container simulates a different ICS environment:

| Container | Scenario | Deadline | Devices | Packets/sec |
|-----------|----------|----------|---------|-------------|
| scenario-water | Water Treatment Plant | 200 ms | 12 | 160 |
| scenario-manufacturing | Manufacturing Assembly Line | 100 ms | 17 | 1200 |
| scenario-power | Electrical Power Substation | 500 ms | 10 | 60 |
| scenario-pipeline | Oil & Gas Pipeline | 1000 ms | 18 | 30 |
| scenario-building | Building Automation System | 2000 ms | 23 | 100 |

## 6. Network Configuration

- **Network Driver:** bridge
- **Subnet:** 172.28.0.0/16
- **Isolation:** All containers share an isolated Docker network
- **Volume:** Results are persisted to a bind-mounted volume at `./results`

## 7. Resource Multiplier Explained

The `resource_multiplier` parameter scales cryptographic operation times to simulate slower hardware:

- **0.5x** = 2x faster than baseline (SCADA server with 2 GHz CPU)
- **1.0x** = Baseline performance (1 GHz PLC)
- **3.0x** = 3x slower (300 MHz RTU)
- **10.0x** = 10x slower (100 MHz actuator)
- **20.0x** = 20x slower (50 MHz legacy sensor)

This is calculated from real device specs: `multiplier = 1000 / cpu_mhz`

## 8. Running the Testbed

```bash
# Build and run all 13 containers
cd docker/
RESULTS_DIR=../results docker compose up --build

# Run specific service
docker compose up --build device-sensor-low

# Run only scenario tests
docker compose up --build scenario-water scenario-manufacturing scenario-power scenario-pipeline scenario-building

# Merge results
cd ..
python3 merge_results.py
```

## 9. Output

Each container writes a JSON file to the shared results volume:

| Container | Output File |
|-----------|------------|
| device-sensor-low | sensor_low.json |
| device-actuator-low | actuator_low.json |
| device-rtu-medium | rtu_medium.json |
| device-rtu-medium-2 | rtu_medium_2.json |
| device-plc-high | plc_high.json |
| device-scada-high | scada_high.json |
| scenario-water | scenario_water.json |
| scenario-manufacturing | scenario_manufacturing.json |
| scenario-power | scenario_power.json |
| scenario-pipeline | scenario_pipeline.json |
| scenario-building | scenario_building.json |
| determinism-analysis | determinism.json |
| attack-simulation | attacks.json |

After all containers complete, `merge_results.py` combines the 13 output files into `results/all_results.json`.

## 10. Docker Image

All containers share a single Docker image built from `docker/Dockerfile`:

- **Base image:** `python:3.11-slim`
- **Dependencies:** cryptography, numpy (installed via pip)
- **Entrypoint:** Python benchmark runner accepting CLI arguments
- **No network access required:** All cryptographic operations are local
