"""
Benchmark script designed to run inside Docker containers with resource constraints.
This is the main entry point for benchmarks within the testbed.

Runs PQC, symmetric, KDF, and hybrid session benchmarks,
collecting results to JSON for the coordinator to aggregate.
"""

import os
import sys
import json
import time
import argparse
import traceback

# Add parent to path
sys.path.insert(0, "/app")

import numpy as np
from src.crypto.pqc import PQCEngine, PQC_PARAMS, simulate_pqc_handshake
from src.crypto.symmetric import SymmetricEngine, SYMMETRIC_PARAMS, benchmark_symmetric
from src.crypto.kdf import KDFEngine, KDF_PARAMS, benchmark_kdf
from src.crypto.hybrid_session import (
    HybridSession, HybridSessionConfig, benchmark_hybrid_session
)
from src.modbus.protocol import (
    ModbusCryptoMiddleware, generate_modbus_packet, generate_traffic_pattern
)
from src.attacks.attack_simulator import AttackSimulator


def benchmark_pqc_algorithms(resource_multiplier: float = 1.0,
                              iterations: int = 20) -> dict:
    """Benchmark all PQC algorithms."""
    results = {}
    for algo_name in PQC_PARAMS:
        try:
            engine = PQCEngine(algo_name, resource_multiplier)
            
            keygen_times = []
            encaps_times = []
            decaps_times = []
            
            for _ in range(iterations):
                kp = engine.keygen()
                keygen_times.append(kp.generation_time)
                
                enc = engine.encapsulate(kp.public_key)
                encaps_times.append(enc.encaps_time)
                
                dec = engine.decapsulate(kp.secret_key, enc.ciphertext)
                decaps_times.append(dec.decaps_time)
            
            params = PQC_PARAMS[algo_name]
            results[algo_name] = {
                "name": params["name"],
                "security_level": params["nist_level"],
                "pk_size": params["pk_size"],
                "ct_size": params["ct_size"],
                "keygen": {
                    "mean": float(np.mean(keygen_times)),
                    "std": float(np.std(keygen_times)),
                    "p95": float(np.percentile(keygen_times, 95)),
                    "p99": float(np.percentile(keygen_times, 99)),
                    "min": float(np.min(keygen_times)),
                    "max": float(np.max(keygen_times)),
                },
                "encaps": {
                    "mean": float(np.mean(encaps_times)),
                    "std": float(np.std(encaps_times)),
                    "p95": float(np.percentile(encaps_times, 95)),
                    "p99": float(np.percentile(encaps_times, 99)),
                    "min": float(np.min(encaps_times)),
                    "max": float(np.max(encaps_times)),
                },
                "decaps": {
                    "mean": float(np.mean(decaps_times)),
                    "std": float(np.std(decaps_times)),
                    "p95": float(np.percentile(decaps_times, 95)),
                    "p99": float(np.percentile(decaps_times, 99)),
                    "min": float(np.min(decaps_times)),
                    "max": float(np.max(decaps_times)),
                },
                "total_handshake_mean": float(
                    np.mean(keygen_times) + np.mean(encaps_times) + np.mean(decaps_times)
                ),
            }
        except Exception as e:
            results[algo_name] = {"error": str(e)}
    
    return results


def benchmark_symmetric_algorithms(resource_multiplier: float = 1.0,
                                    iterations: int = 50) -> dict:
    """Benchmark all symmetric algorithms."""
    results = {}
    packet_sizes = [12, 50, 100, 250, 500]
    
    for algo_name in SYMMETRIC_PARAMS:
        try:
            results[algo_name] = benchmark_symmetric(
                algo_name, packet_sizes, iterations, resource_multiplier
            )
        except Exception as e:
            results[algo_name] = {"error": str(e)}
    
    return results


def benchmark_kdf_algorithms(resource_multiplier: float = 1.0,
                              iterations: int = 200) -> dict:
    """Benchmark all KDF algorithms."""
    results = {}
    for algo_name in KDF_PARAMS:
        try:
            results[algo_name] = benchmark_kdf(algo_name, iterations, resource_multiplier)
        except Exception as e:
            results[algo_name] = {"error": str(e)}
    
    return results


def benchmark_hybrid_sessions(resource_multiplier: float = 1.0,
                               iterations: int = 20) -> dict:
    """Benchmark hybrid sessions (PQC + Symmetric combinations)."""
    # Test representative combinations
    pqc_algos = ["kyber512", "kyber768", "kyber1024", "ntru_hps2048509",
                 "lightsaber", "saber", "frodokem640"]
    sym_algos = ["chacha20_poly1305", "aes128_gcm", "aes256_gcm", "ascon128"]
    kdf_algo = "hkdf_sha256"
    packet_sizes = [12, 50, 100, 250, 500]
    
    results = {}
    for pqc in pqc_algos:
        for sym in sym_algos:
            combo_key = f"{pqc}+{sym}"
            try:
                results[combo_key] = benchmark_hybrid_session(
                    pqc, sym, kdf_algo, packet_sizes, iterations, resource_multiplier
                )
            except Exception as e:
                results[combo_key] = {"error": str(e)}
    
    return results


def run_attack_simulations(resource_multiplier: float = 1.0) -> dict:
    """Run all attack simulations."""
    pqc_algos = ["kyber768", "kyber1024"]
    sym_algos = ["chacha20_poly1305", "aes256_gcm"]
    
    results = {}
    for pqc in pqc_algos:
        for sym in sym_algos:
            config = HybridSessionConfig(
                pqc_algorithm=pqc,
                symmetric_algorithm=sym,
                resource_multiplier=resource_multiplier,
            )
            simulator = AttackSimulator(config)
            attack_results = simulator.run_all_attacks(num_packets=30)
            summary = simulator.get_summary()
            
            combo_key = f"{pqc}+{sym}"
            results[combo_key] = summary
    
    return results


def benchmark_baseline_modbus(num_packets: int = 500) -> dict:
    """Benchmark unencrypted Modbus TCP baseline."""
    packets = generate_traffic_pattern("periodic", duration_seconds=5.0,
                                       interval_ms=10.0, device_count=5)
    
    # Measure serialization/deserialization times
    serialize_times = []
    deserialize_times = []
    sizes = []
    
    for pkt in packets[:num_packets]:
        t0 = time.perf_counter()
        raw = pkt.to_bytes()
        serialize_times.append(time.perf_counter() - t0)
        sizes.append(len(raw))
        
        t0 = time.perf_counter()
        from src.modbus.protocol import ModbusTCPPacket
        recovered = ModbusTCPPacket.from_bytes(raw)
        deserialize_times.append(time.perf_counter() - t0)
    
    return {
        "num_packets": len(serialize_times),
        "serialize_time_mean": float(np.mean(serialize_times)),
        "serialize_time_p95": float(np.percentile(serialize_times, 95)),
        "deserialize_time_mean": float(np.mean(deserialize_times)),
        "deserialize_time_p95": float(np.percentile(deserialize_times, 95)),
        "packet_size_mean": float(np.mean(sizes)),
        "packet_size_min": int(np.min(sizes)),
        "packet_size_max": int(np.max(sizes)),
        "throughput_estimate_pps": float(1.0 / np.mean(serialize_times)) if np.mean(serialize_times) > 0 else 0,
    }


def run_scenario_benchmark(scenario_name: str, resource_multiplier: float,
                            duration_seconds: float = 5.0) -> dict:
    """Run benchmark for a specific scenario."""
    from src.simulation.scenarios import ALL_SCENARIOS
    
    if scenario_name not in ALL_SCENARIOS:
        return {"error": f"Unknown scenario: {scenario_name}"}
    
    scenario = ALL_SCENARIOS[scenario_name]
    results = {"scenario": scenario.name, "devices": []}
    
    pqc_algos = ["kyber512", "kyber768"]
    sym_algos = ["chacha20_poly1305", "aes256_gcm"]
    
    for device in scenario.devices[:8]:  # Limit to first 8 for speed
        dev_result = {
            "name": device.name,
            "type": device.device_type,
            "tier": device.resource_tier,
            "cpu_mhz": device.cpu_mhz,
            "ram_kb": device.ram_kb,
            "combos": {},
        }
        
        dev_multiplier = device.resource_multiplier
        
        for pqc in pqc_algos:
            for sym in sym_algos:
                combo = f"{pqc}+{sym}"
                try:
                    config = HybridSessionConfig(
                        pqc_algorithm=pqc,
                        symmetric_algorithm=sym,
                        resource_multiplier=dev_multiplier,
                    )
                    
                    session = HybridSession(config)
                    handshake = session.establish()
                    
                    # Encrypt some packets
                    protect_times = []
                    for j in range(20):
                        plaintext = os.urandom(device.packet_size_bytes)
                        aad = b"modbus"
                        result = session.protect_packet(plaintext, aad)
                        protect_times.append(result.total_time)
                    
                    session.close()
                    
                    dev_result["combos"][combo] = {
                        "handshake_time": handshake["total_handshake_time"],
                        "protect_mean": float(np.mean(protect_times)),
                        "protect_p95": float(np.percentile(protect_times, 95)),
                        "protect_p99": float(np.percentile(protect_times, 99)),
                        "meets_deadline": float(np.percentile(protect_times, 99)) * 1000 < scenario.max_latency_ms,
                    }
                except Exception as e:
                    dev_result["combos"][combo] = {"error": str(e)}
        
        results["devices"].append(dev_result)
    
    return results


def run_determinism_analysis(resource_multiplier: float = 1.0,
                              iterations: int = 200) -> dict:
    """
    Perform determinism analysis of cryptographic operations.
    Measures CoV, jitter, WCET headroom, and crypto budget compliance.
    """
    results = {}
    
    pqc_algos = ["kyber512", "kyber768", "kyber1024", "lightsaber", "saber"]
    sym_algos = ["chacha20_poly1305", "aes128_gcm", "aes256_gcm", "ascon128"]
    cycle_times_ms = [50, 100, 500, 1000, 5000]  # Different ICS cycle times
    
    for pqc in pqc_algos:
        for sym in sym_algos:
            combo = f"{pqc}+{sym}"
            try:
                config = HybridSessionConfig(
                    pqc_algorithm=pqc,
                    symmetric_algorithm=sym,
                    resource_multiplier=resource_multiplier,
                )
                
                session = HybridSession(config)
                session.establish()
                
                protect_times = []
                for _ in range(iterations):
                    plaintext = os.urandom(100)
                    result = session.protect_packet(plaintext, b"aad")
                    protect_times.append(result.total_time * 1000)  # Convert to ms
                
                session.close()
                
                times = np.array(protect_times)
                mean_ms = float(np.mean(times))
                std_ms = float(np.std(times))
                p99_ms = float(np.percentile(times, 99))
                max_ms = float(np.max(times))
                min_ms = float(np.min(times))
                
                cov = float(std_ms / mean_ms) if mean_ms > 0 else 0
                jitter = float(max_ms - min_ms)
                wcet_headroom = float(p99_ms / mean_ms) if mean_ms > 0 else 0
                
                # Budget compliance for different cycle times
                budget_compliance = {}
                for ct in cycle_times_ms:
                    budget_pct = (mean_ms / ct) * 100
                    passes = budget_pct < 10  # Must use less than 10% of cycle time
                    budget_compliance[f"{ct}ms"] = {
                        "crypto_budget_pct": round(budget_pct, 4),
                        "passes": passes,
                    }
                
                results[combo] = {
                    "mean_ms": round(mean_ms, 6),
                    "std_ms": round(std_ms, 6),
                    "p95_ms": round(float(np.percentile(times, 95)), 6),
                    "p99_ms": round(p99_ms, 6),
                    "min_ms": round(min_ms, 6),
                    "max_ms": round(max_ms, 6),
                    "cov": round(cov, 6),
                    "jitter_ms": round(jitter, 6),
                    "wcet_headroom": round(wcet_headroom, 4),
                    "budget_compliance": budget_compliance,
                    "latency_histogram": {
                        "bins": [round(b, 6) for b in np.histogram(times, bins=20)[1].tolist()],
                        "counts": np.histogram(times, bins=20)[0].tolist(),
                    },
                }
            except Exception as e:
                results[combo] = {"error": str(e), "traceback": traceback.format_exc()}
    
    return results


def main():
    parser = argparse.ArgumentParser(description="ICS Crypto Framework Benchmarks")
    parser.add_argument("--device-name", default="default",
                       help="Device name for identification")
    parser.add_argument("--device-tier", default="high",
                       choices=["low", "medium", "high"],
                       help="Device resource tier")
    parser.add_argument("--resource-multiplier", type=float, default=1.0,
                       help="Resource multiplier for timing simulation")
    parser.add_argument("--output", default="/app/results/benchmark_results.json",
                       help="Output JSON file path")
    parser.add_argument("--mode", default="full",
                       choices=["full", "pqc", "symmetric", "kdf", "hybrid",
                               "attacks", "baseline", "scenario", "determinism"],
                       help="Benchmark mode")
    parser.add_argument("--scenario", default=None,
                       help="Scenario name for scenario mode")
    parser.add_argument("--iterations", type=int, default=20,
                       help="Number of iterations per benchmark")
    
    args = parser.parse_args()
    
    rm = args.resource_multiplier
    iters = args.iterations
    
    print(f"=== ICS Crypto Benchmark: {args.device_name} ===")
    print(f"Device tier: {args.device_tier}, Resource multiplier: {rm}")
    print(f"Mode: {args.mode}, Iterations: {iters}")
    
    all_results = {
        "device_name": args.device_name,
        "device_tier": args.device_tier,
        "resource_multiplier": rm,
        "timestamp": time.time(),
        "mode": args.mode,
    }
    
    try:
        if args.mode in ("full", "baseline"):
            print("Running baseline benchmark...")
            all_results["baseline"] = benchmark_baseline_modbus(200)
        
        if args.mode in ("full", "pqc"):
            print("Running PQC benchmarks...")
            all_results["pqc"] = benchmark_pqc_algorithms(rm, iters)
        
        if args.mode in ("full", "symmetric"):
            print("Running symmetric benchmarks...")
            all_results["symmetric"] = benchmark_symmetric_algorithms(rm, iters)
        
        if args.mode in ("full", "kdf"):
            print("Running KDF benchmarks...")
            all_results["kdf"] = benchmark_kdf_algorithms(rm, max(iters * 5, 100))
        
        if args.mode in ("full", "hybrid"):
            print("Running hybrid session benchmarks...")
            all_results["hybrid"] = benchmark_hybrid_sessions(rm, max(iters // 2, 5))
        
        if args.mode in ("full", "attacks"):
            print("Running attack simulations...")
            all_results["attacks"] = run_attack_simulations(rm)
        
        if args.mode in ("full", "determinism"):
            print("Running determinism analysis...")
            all_results["determinism"] = run_determinism_analysis(rm, max(iters * 5, 100))
        
        if args.mode == "scenario" and args.scenario:
            print(f"Running scenario benchmark: {args.scenario}...")
            all_results["scenario"] = run_scenario_benchmark(args.scenario, rm)
        
    except Exception as e:
        all_results["error"] = str(e)
        all_results["traceback"] = traceback.format_exc()
        print(f"Error: {e}")
        traceback.print_exc()
    
    # Save results
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    with open(args.output, "w") as f:
        json.dump(all_results, f, indent=2, default=str)
    
    print(f"Results saved to {args.output}")
    return all_results


if __name__ == "__main__":
    main()
