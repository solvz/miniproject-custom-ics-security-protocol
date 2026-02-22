#!/usr/bin/env python3
"""
Main orchestrator: builds Docker testbed, runs all benchmarks in
resource-constrained containers, and collects results.
"""

import os
import sys
import json
import time
import subprocess
import shutil
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent
DOCKER_DIR = PROJECT_ROOT / "docker"
RESULTS_DIR = PROJECT_ROOT / "results"
RESULTS_DIR.mkdir(exist_ok=True)


def run_cmd(cmd, cwd=None, timeout=600):
    """Run a shell command and return output."""
    print(f"  $ {cmd}")
    result = subprocess.run(
        cmd, shell=True, cwd=cwd or PROJECT_ROOT,
        capture_output=True, text=True, timeout=timeout
    )
    if result.returncode != 0:
        print(f"  STDERR: {result.stderr[:500]}")
    return result


def build_testbed():
    """Build Docker images."""
    print("\n=== Building Docker Testbed ===")
    result = run_cmd(
        f"docker compose -f docker/docker-compose.yml build",
        timeout=300
    )
    if result.returncode != 0:
        print(f"Build failed: {result.stderr}")
        return False
    print("  Build successful.")
    return True


def run_testbed():
    """Run all containers and wait for completion."""
    print("\n=== Running Testbed Benchmarks ===")
    
    # Set results directory for volume mount
    env = os.environ.copy()
    env["RESULTS_DIR"] = str(RESULTS_DIR)
    
    # Run all services
    result = subprocess.run(
        f"docker compose -f docker/docker-compose.yml up --abort-on-container-exit 2>&1 || "
        f"docker compose -f docker/docker-compose.yml up 2>&1",
        shell=True, cwd=PROJECT_ROOT, env=env,
        capture_output=True, text=True, timeout=1800  # 30 min timeout
    )
    
    print(f"  Containers finished. Return code: {result.returncode}")
    if result.stdout:
        # Print last 50 lines
        lines = result.stdout.strip().split("\n")
        for line in lines[-50:]:
            print(f"  {line}")
    
    return True


def cleanup_testbed():
    """Clean up Docker resources."""
    print("\n=== Cleaning up ===")
    run_cmd("docker compose -f docker/docker-compose.yml down -v 2>/dev/null || true")


def collect_results():
    """Collect and merge all result files."""
    print("\n=== Collecting Results ===")
    
    all_results = {
        "metadata": {
            "timestamp": time.time(),
            "source": "docker_testbed",
            "project": "ICS Hybrid Cryptographic Framework",
        },
        "devices": {},
        "scenarios": {},
        "determinism": {},
        "attacks": {},
    }
    
    json_files = list(RESULTS_DIR.glob("*.json"))
    print(f"  Found {len(json_files)} result files")
    
    for jf in json_files:
        try:
            with open(jf) as f:
                data = json.load(f)
            
            name = jf.stem
            if name.startswith("scenario_"):
                all_results["scenarios"][name] = data
            elif name == "determinism":
                all_results["determinism"] = data
            elif name == "attacks":
                all_results["attacks"] = data
            else:
                all_results["devices"][name] = data
            
            print(f"  Loaded: {jf.name}")
        except Exception as e:
            print(f"  Error loading {jf.name}: {e}")
    
    # Save merged results
    merged_path = RESULTS_DIR / "all_results.json"
    with open(merged_path, "w") as f:
        json.dump(all_results, f, indent=2, default=str)
    print(f"  Merged results saved to {merged_path}")
    
    return all_results


def run_local_fallback():
    """If Docker is not available, run benchmarks locally with simulated constraints."""
    print("\n=== Running Local Fallback (simulated constraints) ===")
    
    sys.path.insert(0, str(PROJECT_ROOT))
    from benchmarks.run_benchmark import (
        benchmark_pqc_algorithms,
        benchmark_symmetric_algorithms,
        benchmark_kdf_algorithms,
        benchmark_hybrid_sessions,
        run_attack_simulations,
        benchmark_baseline_modbus,
        run_determinism_analysis,
        run_scenario_benchmark,
    )
    
    all_results = {
        "metadata": {
            "timestamp": time.time(),
            "source": "local_simulated",
            "project": "ICS Hybrid Cryptographic Framework",
        },
        "devices": {},
        "scenarios": {},
        "determinism": {},
        "attacks": {},
    }
    
    # Run for each device tier
    device_configs = [
        ("sensor_low", "low", 20.0, 10),
        ("actuator_low", "low", 10.0, 10),
        ("rtu_medium", "medium", 3.0, 15),
        ("rtu_medium_2", "medium", 2.0, 15),
        ("plc_high", "high", 1.0, 20),
        ("scada_high", "high", 0.5, 20),
    ]
    
    for name, tier, rm, iters in device_configs:
        print(f"\n--- Benchmarking device: {name} (tier={tier}, rm={rm}) ---")
        device_result = {
            "device_name": name,
            "device_tier": tier,
            "resource_multiplier": rm,
            "timestamp": time.time(),
        }
        
        device_result["baseline"] = benchmark_baseline_modbus(100)
        print(f"  Baseline done")
        
        device_result["pqc"] = benchmark_pqc_algorithms(rm, iters)
        print(f"  PQC done")
        
        device_result["symmetric"] = benchmark_symmetric_algorithms(rm, iters)
        print(f"  Symmetric done")
        
        device_result["kdf"] = benchmark_kdf_algorithms(rm, iters * 5)
        print(f"  KDF done")
        
        device_result["hybrid"] = benchmark_hybrid_sessions(rm, max(iters // 2, 5))
        print(f"  Hybrid done")
        
        all_results["devices"][name] = device_result
        
        # Save intermediate
        with open(RESULTS_DIR / f"{name}.json", "w") as f:
            json.dump(device_result, f, indent=2, default=str)
    
    # Attack simulations
    print("\n--- Running attack simulations ---")
    all_results["attacks"] = run_attack_simulations(1.0)
    with open(RESULTS_DIR / "attacks.json", "w") as f:
        json.dump(all_results["attacks"], f, indent=2, default=str)
    
    # Determinism analysis
    print("\n--- Running determinism analysis ---")
    all_results["determinism"] = run_determinism_analysis(1.0, 100)
    with open(RESULTS_DIR / "determinism.json", "w") as f:
        json.dump(all_results["determinism"], f, indent=2, default=str)
    
    # Scenario benchmarks
    scenarios = ["water_treatment", "manufacturing", "power_substation",
                 "oil_gas_pipeline", "building_automation"]
    for sc in scenarios:
        print(f"\n--- Running scenario: {sc} ---")
        all_results["scenarios"][f"scenario_{sc}"] = run_scenario_benchmark(sc, 1.0)
        with open(RESULTS_DIR / f"scenario_{sc}.json", "w") as f:
            json.dump(all_results["scenarios"][f"scenario_{sc}"], f, indent=2, default=str)
    
    # Save merged results
    merged_path = RESULTS_DIR / "all_results.json"
    with open(merged_path, "w") as f:
        json.dump(all_results, f, indent=2, default=str)
    print(f"\nAll results saved to {merged_path}")
    
    return all_results


def main():
    print("=" * 60)
    print("ICS Hybrid Cryptographic Framework - Benchmark Orchestrator")
    print("=" * 60)
    
    RESULTS_DIR.mkdir(exist_ok=True)
    
    # Check if Docker is available
    docker_check = run_cmd("docker info 2>/dev/null")
    docker_available = docker_check.returncode == 0
    
    compose_check = run_cmd("docker compose version 2>/dev/null")
    compose_available = compose_check.returncode == 0
    
    if docker_available and compose_available:
        print("Docker and Docker Compose detected.")
        success = build_testbed()
        if success:
            try:
                run_testbed()
            except subprocess.TimeoutExpired:
                print("Testbed timed out, collecting partial results...")
            finally:
                cleanup_testbed()
            
            results = collect_results()
        else:
            print("Docker build failed, falling back to local execution.")
            results = run_local_fallback()
    else:
        print("Docker not available. Running benchmarks locally with simulated constraints.")
        results = run_local_fallback()
    
    print("\n=== Benchmark Complete ===")
    print(f"Results directory: {RESULTS_DIR}")
    
    # Print summary
    if "devices" in results:
        print(f"\nDevices benchmarked: {len(results['devices'])}")
    if "scenarios" in results:
        print(f"Scenarios tested: {len(results['scenarios'])}")
    if "attacks" in results:
        attack_data = results["attacks"]
        if isinstance(attack_data, dict) and not attack_data.get("error"):
            total_combos = len(attack_data)
            print(f"Attack combos tested: {total_combos}")
    
    return results


if __name__ == "__main__":
    main()
