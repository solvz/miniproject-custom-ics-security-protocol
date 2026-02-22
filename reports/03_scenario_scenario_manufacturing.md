# Scenario Report: Manufacturing Assembly Line

## 1. Scenario Description

**Manufacturing Assembly Line** -- 12 PLCs coordinating robotic arms and conveyors with tight timing

| Parameter | Value |
|-----------|-------|
| Maximum Latency | 100.0 ms |
| Control Loop Cycle | 100.0 ms |
| Packets/Second | 1200 |
| Reliability Target | 0.9999 |
| Total Devices | 17 |
| Devices Benchmarked | 8 |

## 2. Compliance Summary

- **Total Combos Tested:** 32
- **Passing (Meets Deadline):** 32
- **Compliance Rate:** 100.0%

## 3. Device Results

### PLC-Robot-1

- **Type:** plc  |  **Tier:** high  |  **CPU:** 1500 MHz  |  **RAM:** 8192 KB

| Algorithm Combo | Handshake (ms) | Protect Mean (us) | P95 (us) | P99 (us) | Meets Deadline |
|----------------|---------------|-------------------|----------|----------|----------------|
| kyber512+chacha20_poly1305 | 1.721 | 13.78 | 21.91 | 50.44 | YES |
| kyber512+aes256_gcm | 0.431 | 9.25 | 11.64 | 21.27 | YES |
| kyber768+chacha20_poly1305 | 0.625 | 8.19 | 9.45 | 13.51 | YES |
| kyber768+aes256_gcm | 0.625 | 8.48 | 9.96 | 14.62 | YES |

### PLC-Robot-2

- **Type:** plc  |  **Tier:** high  |  **CPU:** 1500 MHz  |  **RAM:** 8192 KB

| Algorithm Combo | Handshake (ms) | Protect Mean (us) | P95 (us) | P99 (us) | Meets Deadline |
|----------------|---------------|-------------------|----------|----------|----------------|
| kyber512+chacha20_poly1305 | 0.386 | 8.93 | 13.10 | 21.59 | YES |
| kyber512+aes256_gcm | 0.390 | 9.79 | 14.22 | 21.33 | YES |
| kyber768+chacha20_poly1305 | 0.618 | 8.52 | 13.14 | 13.73 | YES |
| kyber768+aes256_gcm | 0.623 | 8.59 | 12.44 | 20.11 | YES |

### PLC-Robot-3

- **Type:** plc  |  **Tier:** high  |  **CPU:** 1500 MHz  |  **RAM:** 8192 KB

| Algorithm Combo | Handshake (ms) | Protect Mean (us) | P95 (us) | P99 (us) | Meets Deadline |
|----------------|---------------|-------------------|----------|----------|----------------|
| kyber512+chacha20_poly1305 | 0.384 | 7.89 | 8.78 | 11.66 | YES |
| kyber512+aes256_gcm | 0.381 | 9.08 | 12.63 | 22.44 | YES |
| kyber768+chacha20_poly1305 | 0.616 | 9.01 | 12.05 | 19.02 | YES |
| kyber768+aes256_gcm | 0.688 | 26.80 | 55.02 | 264.91 | YES |

### PLC-Robot-4

- **Type:** plc  |  **Tier:** high  |  **CPU:** 1500 MHz  |  **RAM:** 8192 KB

| Algorithm Combo | Handshake (ms) | Protect Mean (us) | P95 (us) | P99 (us) | Meets Deadline |
|----------------|---------------|-------------------|----------|----------|----------------|
| kyber512+chacha20_poly1305 | 0.390 | 8.35 | 10.18 | 14.68 | YES |
| kyber512+aes256_gcm | 0.386 | 8.87 | 13.71 | 15.59 | YES |
| kyber768+chacha20_poly1305 | 0.657 | 12.50 | 13.92 | 21.87 | YES |
| kyber768+aes256_gcm | 0.635 | 8.80 | 15.05 | 17.17 | YES |

### PLC-Robot-5

- **Type:** plc  |  **Tier:** high  |  **CPU:** 1500 MHz  |  **RAM:** 8192 KB

| Algorithm Combo | Handshake (ms) | Protect Mean (us) | P95 (us) | P99 (us) | Meets Deadline |
|----------------|---------------|-------------------|----------|----------|----------------|
| kyber512+chacha20_poly1305 | 0.390 | 9.09 | 11.23 | 14.28 | YES |
| kyber512+aes256_gcm | 0.388 | 8.04 | 9.28 | 13.73 | YES |
| kyber768+chacha20_poly1305 | 0.618 | 7.98 | 9.48 | 12.49 | YES |
| kyber768+aes256_gcm | 0.629 | 12.17 | 13.18 | 20.06 | YES |

### PLC-Robot-6

- **Type:** plc  |  **Tier:** high  |  **CPU:** 1500 MHz  |  **RAM:** 8192 KB

| Algorithm Combo | Handshake (ms) | Protect Mean (us) | P95 (us) | P99 (us) | Meets Deadline |
|----------------|---------------|-------------------|----------|----------|----------------|
| kyber512+chacha20_poly1305 | 0.398 | 10.82 | 13.85 | 20.17 | YES |
| kyber512+aes256_gcm | 0.397 | 11.27 | 14.26 | 17.79 | YES |
| kyber768+chacha20_poly1305 | 0.640 | 10.41 | 14.18 | 17.10 | YES |
| kyber768+aes256_gcm | 0.641 | 8.47 | 10.34 | 18.53 | YES |

### PLC-Conveyor-1

- **Type:** plc  |  **Tier:** high  |  **CPU:** 1000 MHz  |  **RAM:** 4096 KB

| Algorithm Combo | Handshake (ms) | Protect Mean (us) | P95 (us) | P99 (us) | Meets Deadline |
|----------------|---------------|-------------------|----------|----------|----------------|
| kyber512+chacha20_poly1305 | 0.580 | 8.70 | 10.87 | 20.40 | YES |
| kyber512+aes256_gcm | 0.568 | 13.00 | 30.35 | 46.07 | YES |
| kyber768+chacha20_poly1305 | 0.928 | 8.39 | 9.65 | 15.50 | YES |
| kyber768+aes256_gcm | 0.950 | 9.03 | 16.71 | 20.39 | YES |

### PLC-Conveyor-2

- **Type:** plc  |  **Tier:** high  |  **CPU:** 1000 MHz  |  **RAM:** 4096 KB

| Algorithm Combo | Handshake (ms) | Protect Mean (us) | P95 (us) | P99 (us) | Meets Deadline |
|----------------|---------------|-------------------|----------|----------|----------------|
| kyber512+chacha20_poly1305 | 0.578 | 8.24 | 11.71 | 13.80 | YES |
| kyber512+aes256_gcm | 0.568 | 8.84 | 12.83 | 15.18 | YES |
| kyber768+chacha20_poly1305 | 0.917 | 7.84 | 8.55 | 11.11 | YES |
| kyber768+aes256_gcm | 0.919 | 10.13 | 16.17 | 36.53 | YES |

## 4. Analysis

All algorithm combinations meet the 100.0 ms deadline for Manufacturing Assembly Line.
The results demonstrate that post-quantum cryptographic protection can be applied
to this ICS scenario without violating real-time constraints.

### Key Findings

- **Fastest Handshake:** Kyber-512 + AES-256-GCM consistently shows the lowest handshake times
- **Most Consistent:** Kyber-768 variants show stable protect times with low jitter
- **All devices tested meet deadline:** Every combination operates within the 100.0 ms requirement
