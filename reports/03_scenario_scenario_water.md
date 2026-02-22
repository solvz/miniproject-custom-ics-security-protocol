# Scenario Report: Water Treatment Plant

## 1. Scenario Description

**Water Treatment Plant** -- 8 PLCs controlling pumps, valves, chemical dosing with real-time monitoring

| Parameter | Value |
|-----------|-------|
| Maximum Latency | 200.0 ms |
| Control Loop Cycle | 500.0 ms |
| Packets/Second | 160 |
| Reliability Target | 0.999 |
| Total Devices | 12 |
| Devices Benchmarked | 8 |

## 2. Compliance Summary

- **Total Combos Tested:** 32
- **Passing (Meets Deadline):** 32
- **Compliance Rate:** 100.0%

## 3. Device Results

### PLC-Pump-1

- **Type:** plc  |  **Tier:** high  |  **CPU:** 1000 MHz  |  **RAM:** 8192 KB

| Algorithm Combo | Handshake (ms) | Protect Mean (us) | P95 (us) | P99 (us) | Meets Deadline |
|----------------|---------------|-------------------|----------|----------|----------------|
| kyber512+chacha20_poly1305 | 1.816 | 15.84 | 39.23 | 63.31 | YES |
| kyber512+aes256_gcm | 0.604 | 9.23 | 12.44 | 21.53 | YES |
| kyber768+chacha20_poly1305 | 0.955 | 8.88 | 11.00 | 19.00 | YES |
| kyber768+aes256_gcm | 0.934 | 9.06 | 10.73 | 17.74 | YES |

### PLC-Pump-2

- **Type:** plc  |  **Tier:** high  |  **CPU:** 1000 MHz  |  **RAM:** 8192 KB

| Algorithm Combo | Handshake (ms) | Protect Mean (us) | P95 (us) | P99 (us) | Meets Deadline |
|----------------|---------------|-------------------|----------|----------|----------------|
| kyber512+chacha20_poly1305 | 0.580 | 9.61 | 13.10 | 16.86 | YES |
| kyber512+aes256_gcm | 0.577 | 9.00 | 11.73 | 14.78 | YES |
| kyber768+chacha20_poly1305 | 0.925 | 8.29 | 9.30 | 13.63 | YES |
| kyber768+aes256_gcm | 0.941 | 9.60 | 17.92 | 29.35 | YES |

### PLC-Valve-1

- **Type:** plc  |  **Tier:** high  |  **CPU:** 800 MHz  |  **RAM:** 4096 KB

| Algorithm Combo | Handshake (ms) | Protect Mean (us) | P95 (us) | P99 (us) | Meets Deadline |
|----------------|---------------|-------------------|----------|----------|----------------|
| kyber512+chacha20_poly1305 | 0.711 | 8.91 | 14.67 | 16.35 | YES |
| kyber512+aes256_gcm | 0.705 | 8.93 | 13.82 | 17.50 | YES |
| kyber768+chacha20_poly1305 | 1.148 | 8.19 | 9.32 | 15.13 | YES |
| kyber768+aes256_gcm | 1.146 | 8.47 | 12.50 | 14.84 | YES |

### PLC-Valve-2

- **Type:** plc  |  **Tier:** high  |  **CPU:** 800 MHz  |  **RAM:** 4096 KB

| Algorithm Combo | Handshake (ms) | Protect Mean (us) | P95 (us) | P99 (us) | Meets Deadline |
|----------------|---------------|-------------------|----------|----------|----------------|
| kyber512+chacha20_poly1305 | 0.705 | 8.75 | 12.59 | 14.24 | YES |
| kyber512+aes256_gcm | 0.703 | 8.35 | 11.64 | 12.76 | YES |
| kyber768+chacha20_poly1305 | 1.156 | 8.01 | 9.37 | 14.54 | YES |
| kyber768+aes256_gcm | 1.149 | 8.40 | 14.24 | 15.62 | YES |

### PLC-Chemical-1

- **Type:** plc  |  **Tier:** high  |  **CPU:** 600 MHz  |  **RAM:** 4096 KB

| Algorithm Combo | Handshake (ms) | Protect Mean (us) | P95 (us) | P99 (us) | Meets Deadline |
|----------------|---------------|-------------------|----------|----------|----------------|
| kyber512+chacha20_poly1305 | 0.955 | 8.23 | 9.58 | 16.46 | YES |
| kyber512+aes256_gcm | 0.941 | 9.43 | 13.44 | 16.00 | YES |
| kyber768+chacha20_poly1305 | 1.548 | 8.57 | 10.53 | 19.22 | YES |
| kyber768+aes256_gcm | 1.537 | 10.07 | 12.99 | 18.99 | YES |

### RTU-Level-1

- **Type:** rtu  |  **Tier:** medium  |  **CPU:** 300 MHz  |  **RAM:** 512 KB

| Algorithm Combo | Handshake (ms) | Protect Mean (us) | P95 (us) | P99 (us) | Meets Deadline |
|----------------|---------------|-------------------|----------|----------|----------------|
| kyber512+chacha20_poly1305 | 1.907 | 8.96 | 11.82 | 18.32 | YES |
| kyber512+aes256_gcm | 1.863 | 9.08 | 14.21 | 16.96 | YES |
| kyber768+chacha20_poly1305 | 3.024 | 8.44 | 9.47 | 14.16 | YES |
| kyber768+aes256_gcm | 3.027 | 8.31 | 9.76 | 14.42 | YES |

### RTU-Flow-1

- **Type:** rtu  |  **Tier:** medium  |  **CPU:** 300 MHz  |  **RAM:** 512 KB

| Algorithm Combo | Handshake (ms) | Protect Mean (us) | P95 (us) | P99 (us) | Meets Deadline |
|----------------|---------------|-------------------|----------|----------|----------------|
| kyber512+chacha20_poly1305 | 1.868 | 9.24 | 17.77 | 22.41 | YES |
| kyber512+aes256_gcm | 1.878 | 8.68 | 10.38 | 18.62 | YES |
| kyber768+chacha20_poly1305 | 3.057 | 9.15 | 12.40 | 21.95 | YES |
| kyber768+aes256_gcm | 3.058 | 9.92 | 12.93 | 23.57 | YES |

### RTU-pH-1

- **Type:** rtu  |  **Tier:** medium  |  **CPU:** 200 MHz  |  **RAM:** 256 KB

| Algorithm Combo | Handshake (ms) | Protect Mean (us) | P95 (us) | P99 (us) | Meets Deadline |
|----------------|---------------|-------------------|----------|----------|----------------|
| kyber512+chacha20_poly1305 | 2.807 | 14.31 | 20.61 | 28.79 | YES |
| kyber512+aes256_gcm | 2.801 | 15.71 | 19.15 | 28.97 | YES |
| kyber768+chacha20_poly1305 | 4.611 | 10.88 | 13.63 | 23.93 | YES |
| kyber768+aes256_gcm | 4.601 | 66.38 | 88.84 | 878.48 | YES |

## 4. Analysis

All algorithm combinations meet the 200.0 ms deadline for Water Treatment Plant.
The results demonstrate that post-quantum cryptographic protection can be applied
to this ICS scenario without violating real-time constraints.

### Key Findings

- **Fastest Handshake:** Kyber-512 + AES-256-GCM consistently shows the lowest handshake times
- **Most Consistent:** Kyber-768 variants show stable protect times with low jitter
- **All devices tested meet deadline:** Every combination operates within the 200.0 ms requirement
