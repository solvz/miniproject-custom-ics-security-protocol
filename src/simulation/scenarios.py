"""
ICS Network Topology and Scenario Simulation.

Defines realistic ICS scenarios with device configurations,
network topology, and traffic patterns.
"""

import time
import os
import json
from dataclasses import dataclass, field, asdict
from typing import Dict, Any, List, Optional


@dataclass
class DeviceProfile:
    """Resource profile for an ICS device."""
    name: str
    device_type: str          # sensor, actuator, rtu, plc, hmi, scada, historian
    ram_kb: int               # Available RAM in KB
    cpu_mhz: int              # CPU speed in MHz
    resource_tier: str         # low, medium, high
    polling_interval_ms: float # How often device communicates
    packet_size_bytes: int     # Typical packet size
    critical: bool = False     # Is this a critical device?

    @property
    def resource_multiplier(self) -> float:
        """Calculate resource multiplier for crypto simulation.
        Higher multiplier = slower (more constrained)."""
        # Base: 1 GHz = 1.0x
        # 100 MHz = 10x slower, 50 MHz = 20x slower
        return 1000.0 / self.cpu_mhz

    @property
    def docker_cpu_limit(self) -> float:
        """CPU limit for Docker container (fraction of 1 core)."""
        return min(self.cpu_mhz / 1000.0, 1.0)

    @property
    def docker_memory_limit(self) -> str:
        """Memory limit for Docker container."""
        if self.ram_kb < 1024:
            return f"{max(self.ram_kb, 6)}k"
        elif self.ram_kb < 1024 * 1024:
            return f"{self.ram_kb // 1024}m"
        else:
            return f"{self.ram_kb // (1024*1024)}g"


@dataclass
class Scenario:
    """An ICS operational scenario."""
    name: str
    description: str
    devices: List[DeviceProfile]
    max_latency_ms: float     # Maximum acceptable latency
    cycle_time_ms: float       # Control loop cycle time
    packets_per_second: int    # Expected packet rate
    duration_hours: float     # Simulation duration
    reliability_target: float  # e.g., 0.9999 for 99.99%
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "device_count": len(self.devices),
            "devices": [asdict(d) for d in self.devices],
            "max_latency_ms": self.max_latency_ms,
            "cycle_time_ms": self.cycle_time_ms,
            "packets_per_second": self.packets_per_second,
            "duration_hours": self.duration_hours,
            "reliability_target": self.reliability_target,
        }


# ---- Define All Scenarios ----

SCENARIO_WATER_TREATMENT = Scenario(
    name="Water Treatment Plant",
    description="8 PLCs controlling pumps, valves, chemical dosing with real-time monitoring",
    max_latency_ms=200.0,
    cycle_time_ms=500.0,
    packets_per_second=160,
    duration_hours=24.0,
    reliability_target=0.999,
    devices=[
        DeviceProfile("PLC-Pump-1", "plc", ram_kb=8192, cpu_mhz=1000, resource_tier="high",
                      polling_interval_ms=500, packet_size_bytes=100, critical=True),
        DeviceProfile("PLC-Pump-2", "plc", ram_kb=8192, cpu_mhz=1000, resource_tier="high",
                      polling_interval_ms=500, packet_size_bytes=100, critical=True),
        DeviceProfile("PLC-Valve-1", "plc", ram_kb=4096, cpu_mhz=800, resource_tier="high",
                      polling_interval_ms=200, packet_size_bytes=50, critical=True),
        DeviceProfile("PLC-Valve-2", "plc", ram_kb=4096, cpu_mhz=800, resource_tier="high",
                      polling_interval_ms=200, packet_size_bytes=50, critical=True),
        DeviceProfile("PLC-Chemical-1", "plc", ram_kb=4096, cpu_mhz=600, resource_tier="high",
                      polling_interval_ms=1000, packet_size_bytes=80, critical=True),
        DeviceProfile("RTU-Level-1", "rtu", ram_kb=512, cpu_mhz=300, resource_tier="medium",
                      polling_interval_ms=500, packet_size_bytes=40),
        DeviceProfile("RTU-Flow-1", "rtu", ram_kb=512, cpu_mhz=300, resource_tier="medium",
                      polling_interval_ms=500, packet_size_bytes=40),
        DeviceProfile("RTU-pH-1", "rtu", ram_kb=256, cpu_mhz=200, resource_tier="medium",
                      polling_interval_ms=1000, packet_size_bytes=30),
        DeviceProfile("Sensor-Temp-1", "sensor", ram_kb=32, cpu_mhz=100, resource_tier="low",
                      polling_interval_ms=5000, packet_size_bytes=12),
        DeviceProfile("Sensor-Pressure-1", "sensor", ram_kb=32, cpu_mhz=50, resource_tier="low",
                      polling_interval_ms=5000, packet_size_bytes=12),
        DeviceProfile("HMI-Operator", "hmi", ram_kb=16384, cpu_mhz=2000, resource_tier="high",
                      polling_interval_ms=1000, packet_size_bytes=200),
        DeviceProfile("SCADA-Server", "scada", ram_kb=16384, cpu_mhz=2000, resource_tier="high",
                      polling_interval_ms=100, packet_size_bytes=500),
    ],
)

SCENARIO_MANUFACTURING = Scenario(
    name="Manufacturing Assembly Line",
    description="12 PLCs coordinating robotic arms and conveyors with tight timing",
    max_latency_ms=100.0,
    cycle_time_ms=100.0,
    packets_per_second=1200,
    duration_hours=24.0,
    reliability_target=0.9999,
    devices=[
        DeviceProfile(f"PLC-Robot-{i}", "plc", ram_kb=8192, cpu_mhz=1500,
                      resource_tier="high", polling_interval_ms=50,
                      packet_size_bytes=120, critical=True)
        for i in range(1, 7)
    ] + [
        DeviceProfile(f"PLC-Conveyor-{i}", "plc", ram_kb=4096, cpu_mhz=1000,
                      resource_tier="high", polling_interval_ms=100,
                      packet_size_bytes=80, critical=True)
        for i in range(1, 7)
    ] + [
        DeviceProfile("Sensor-Proximity-1", "sensor", ram_kb=16, cpu_mhz=50,
                      resource_tier="low", polling_interval_ms=100, packet_size_bytes=12),
        DeviceProfile("Sensor-Proximity-2", "sensor", ram_kb=16, cpu_mhz=50,
                      resource_tier="low", polling_interval_ms=100, packet_size_bytes=12),
        DeviceProfile("Actuator-Gripper-1", "actuator", ram_kb=32, cpu_mhz=100,
                      resource_tier="low", polling_interval_ms=50, packet_size_bytes=20),
        DeviceProfile("HMI-Production", "hmi", ram_kb=16384, cpu_mhz=2000,
                      resource_tier="high", polling_interval_ms=500, packet_size_bytes=300),
        DeviceProfile("SCADA-Master", "scada", ram_kb=16384, cpu_mhz=2000,
                      resource_tier="high", polling_interval_ms=100, packet_size_bytes=500),
    ],
)

SCENARIO_POWER_SUBSTATION = Scenario(
    name="Electrical Power Substation",
    description="6 RTUs monitoring circuit breakers and transformers",
    max_latency_ms=500.0,
    cycle_time_ms=1000.0,
    packets_per_second=60,
    duration_hours=24.0,
    reliability_target=0.9999,
    devices=[
        DeviceProfile(f"RTU-Breaker-{i}", "rtu", ram_kb=1024, cpu_mhz=400,
                      resource_tier="medium", polling_interval_ms=1000,
                      packet_size_bytes=60, critical=True)
        for i in range(1, 4)
    ] + [
        DeviceProfile(f"RTU-Transformer-{i}", "rtu", ram_kb=1024, cpu_mhz=400,
                      resource_tier="medium", polling_interval_ms=5000,
                      packet_size_bytes=80)
        for i in range(1, 4)
    ] + [
        DeviceProfile("Sensor-Current-1", "sensor", ram_kb=32, cpu_mhz=100,
                      resource_tier="low", polling_interval_ms=1000, packet_size_bytes=16),
        DeviceProfile("Sensor-Voltage-1", "sensor", ram_kb=32, cpu_mhz=100,
                      resource_tier="low", polling_interval_ms=1000, packet_size_bytes=16),
        DeviceProfile("HMI-Substation", "hmi", ram_kb=8192, cpu_mhz=1500,
                      resource_tier="high", polling_interval_ms=2000, packet_size_bytes=200),
        DeviceProfile("SCADA-Grid", "scada", ram_kb=16384, cpu_mhz=2000,
                      resource_tier="high", polling_interval_ms=1000, packet_size_bytes=400),
    ],
)

SCENARIO_OIL_GAS_PIPELINE = Scenario(
    name="Oil & Gas Pipeline",
    description="15 geographically distributed RTUs with variable latency",
    max_latency_ms=1000.0,
    cycle_time_ms=5000.0,
    packets_per_second=30,
    duration_hours=24.0,
    reliability_target=0.999,
    devices=[
        DeviceProfile(f"RTU-Station-{i}", "rtu", ram_kb=2048, cpu_mhz=500,
                      resource_tier="medium", polling_interval_ms=5000,
                      packet_size_bytes=100, critical=(i <= 5))
        for i in range(1, 16)
    ] + [
        DeviceProfile("Sensor-Pressure-Pipeline-1", "sensor", ram_kb=32, cpu_mhz=80,
                      resource_tier="low", polling_interval_ms=10000, packet_size_bytes=16),
        DeviceProfile("Sensor-Flow-Pipeline-1", "sensor", ram_kb=32, cpu_mhz=80,
                      resource_tier="low", polling_interval_ms=10000, packet_size_bytes=16),
        DeviceProfile("SCADA-Pipeline", "scada", ram_kb=16384, cpu_mhz=2000,
                      resource_tier="high", polling_interval_ms=1000, packet_size_bytes=500),
    ],
)

SCENARIO_BUILDING_AUTOMATION = Scenario(
    name="Building Automation System",
    description="20 controllers for HVAC, lighting, access control",
    max_latency_ms=2000.0,
    cycle_time_ms=5000.0,
    packets_per_second=100,
    duration_hours=24.0,
    reliability_target=0.99,
    devices=[
        DeviceProfile(f"Controller-HVAC-{i}", "plc", ram_kb=2048, cpu_mhz=400,
                      resource_tier="medium", polling_interval_ms=5000,
                      packet_size_bytes=60)
        for i in range(1, 9)
    ] + [
        DeviceProfile(f"Controller-Light-{i}", "plc", ram_kb=1024, cpu_mhz=200,
                      resource_tier="medium", polling_interval_ms=10000,
                      packet_size_bytes=30)
        for i in range(1, 7)
    ] + [
        DeviceProfile(f"Controller-Access-{i}", "plc", ram_kb=1024, cpu_mhz=300,
                      resource_tier="medium", polling_interval_ms=1000,
                      packet_size_bytes=40)
        for i in range(1, 5)
    ] + [
        DeviceProfile("Sensor-Temp-Room-1", "sensor", ram_kb=16, cpu_mhz=50,
                      resource_tier="low", polling_interval_ms=30000, packet_size_bytes=12),
        DeviceProfile("Sensor-Occupancy-1", "sensor", ram_kb=16, cpu_mhz=50,
                      resource_tier="low", polling_interval_ms=5000, packet_size_bytes=12),
        DeviceProfile("Actuator-Damper-1", "actuator", ram_kb=32, cpu_mhz=100,
                      resource_tier="low", polling_interval_ms=10000, packet_size_bytes=16),
        DeviceProfile("HMI-Facility", "hmi", ram_kb=8192, cpu_mhz=1500,
                      resource_tier="high", polling_interval_ms=5000, packet_size_bytes=200),
        DeviceProfile("SCADA-BMS", "scada", ram_kb=16384, cpu_mhz=2000,
                      resource_tier="high", polling_interval_ms=5000, packet_size_bytes=300),
    ],
)

ALL_SCENARIOS = {
    "water_treatment": SCENARIO_WATER_TREATMENT,
    "manufacturing": SCENARIO_MANUFACTURING,
    "power_substation": SCENARIO_POWER_SUBSTATION,
    "oil_gas_pipeline": SCENARIO_OIL_GAS_PIPELINE,
    "building_automation": SCENARIO_BUILDING_AUTOMATION,
}


def get_all_device_tiers() -> Dict[str, List[DeviceProfile]]:
    """Get all unique device profiles grouped by resource tier."""
    tiers = {"low": [], "medium": [], "high": []}
    seen = set()
    
    for scenario in ALL_SCENARIOS.values():
        for device in scenario.devices:
            key = (device.device_type, device.resource_tier, device.cpu_mhz, device.ram_kb)
            if key not in seen:
                seen.add(key)
                tiers[device.resource_tier].append(device)
    
    return tiers


def get_representative_devices() -> List[DeviceProfile]:
    """Get one representative device per tier for benchmarking."""
    return [
        DeviceProfile("Legacy-Sensor", "sensor", ram_kb=32, cpu_mhz=50,
                      resource_tier="low", polling_interval_ms=5000, packet_size_bytes=12),
        DeviceProfile("Modern-RTU", "rtu", ram_kb=2048, cpu_mhz=400,
                      resource_tier="medium", polling_interval_ms=1000, packet_size_bytes=60),
        DeviceProfile("Industrial-PLC", "plc", ram_kb=8192, cpu_mhz=1000,
                      resource_tier="high", polling_interval_ms=100, packet_size_bytes=100),
        DeviceProfile("SCADA-Server", "scada", ram_kb=16384, cpu_mhz=2000,
                      resource_tier="high", polling_interval_ms=100, packet_size_bytes=500),
    ]
