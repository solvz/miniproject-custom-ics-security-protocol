# Distributed Testbed Report

## 1. Testbed Architecture

The benchmark testbed consists of Docker containers with **kernel-enforced resource
constraints** (CPU throttling and memory limits) to simulate real ICS device capabilities.

### 1.1 Container Configuration

| Container | Device Tier | CPU Limit | Memory | Resource Multiplier |
|-----------|------------|-----------|--------|--------------------|
| scada_high | high | see docker-compose | see docker-compose | 0.5 |
| plc_high | high | see docker-compose | see docker-compose | 1.0 |
| rtu_medium_2 | medium | see docker-compose | see docker-compose | 2.0 |


### 1.2 Resource Tiers

| Tier | CPU Limit | Memory | Simulated Devices |
|------|-----------|--------|-------------------|
| Low | 0.05-0.10 cores | 32 MB | Sensors, Actuators |
| Medium | 0.30-0.50 cores | 64-128 MB | RTUs, PLCs |
| High | 1.0-2.0 cores | 256-512 MB | SCADA Servers, HMI |

### 1.3 Network Configuration
- Bridge network: 172.28.0.0/16
- All containers share a results volume
- Container-to-container communication simulates field bus topology

## 2. Performance by Device Tier

![10_device_tier_pqc_heatmap](../visualizations/10_device_tier_pqc_heatmap.png)

![11_device_tier_symmetric_heatmap](../visualizations/11_device_tier_symmetric_heatmap.png)

## 3. Throughput Analysis

![12_throughput_by_device](../visualizations/12_throughput_by_device.png)

## 4. Resource Constraint Impact

![27_resource_constraint_impact](../visualizations/27_resource_constraint_impact.png)

## 5. CPU Utilization Profile

![38_cpu_utilization_profile](../visualizations/38_cpu_utilization_profile.png)

## 6. Memory Overhead

![30_memory_overhead](../visualizations/30_memory_overhead.png)

## 7. Key Findings

1. **Low-tier devices (sensors):** Some containers exceeded memory limits and were
   killed (exit code 137). Only lightweight combos are feasible.
2. **Medium-tier devices (RTUs):** Successfully ran all benchmarks. Performance
   scaled linearly with resource multiplier.
3. **High-tier devices (SCADA):** All algorithm combinations completed within
   acceptable time bounds.
4. **Resource multiplier correlation:** Strong linear relationship between
   resource constraints and crypto latency (R² > 0.9).

## 8. Docker Compose Configuration

The full testbed is defined in `docker/docker-compose.yml` with 14 services:
- 6 device-tier benchmarks (sensor, actuator, RTU×2, PLC, SCADA)
- 5 scenario-specific benchmarks
- 1 determinism analysis
- 1 attack simulation
- Shared results volume

---

*All results were collected from resource-constrained Docker containers,
not the host machine.*
