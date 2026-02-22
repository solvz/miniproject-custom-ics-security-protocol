# Scenario Report: Building Automation System

## 1. Scenario Description

**Building Automation System** -- 20 controllers for HVAC, lighting, access control

| Parameter | Value |
|-----------|-------|
| Maximum Latency | 2000.0 ms |
| Control Loop Cycle | 5000.0 ms |
| Packets/Second | 100 |
| Reliability Target | 0.99 |
| Total Devices | 23 |
| Devices Benchmarked | 8 |

## 2. Compliance Summary

- **Total Combos Tested:** 32
- **Passing (Meets Deadline):** 32
- **Compliance Rate:** 100.0%

## 3. Device Results

### Controller-HVAC-1

- **Type:** plc  |  **Tier:** medium  |  **CPU:** 400 MHz  |  **RAM:** 2048 KB

| Algorithm Combo | Handshake (ms) | Protect Mean (us) | P95 (us) | P99 (us) | Meets Deadline |
|----------------|---------------|-------------------|----------|----------|----------------|
| kyber512+chacha20_poly1305 | 2.808 | 26.84 | 36.72 | 51.31 | YES |
| kyber512+aes256_gcm | 1.440 | 9.51 | 16.36 | 24.35 | YES |
| kyber768+chacha20_poly1305 | 2.376 | 23.40 | 26.35 | 38.99 | YES |
| kyber768+aes256_gcm | 2.301 | 8.43 | 10.90 | 20.68 | YES |

### Controller-HVAC-2

- **Type:** plc  |  **Tier:** medium  |  **CPU:** 400 MHz  |  **RAM:** 2048 KB

| Algorithm Combo | Handshake (ms) | Protect Mean (us) | P95 (us) | P99 (us) | Meets Deadline |
|----------------|---------------|-------------------|----------|----------|----------------|
| kyber512+chacha20_poly1305 | 1.403 | 7.88 | 9.48 | 14.99 | YES |
| kyber512+aes256_gcm | 1.405 | 8.27 | 13.55 | 15.99 | YES |
| kyber768+chacha20_poly1305 | 2.273 | 7.98 | 9.35 | 13.49 | YES |
| kyber768+aes256_gcm | 2.283 | 9.28 | 11.93 | 15.18 | YES |

### Controller-HVAC-3

- **Type:** plc  |  **Tier:** medium  |  **CPU:** 400 MHz  |  **RAM:** 2048 KB

| Algorithm Combo | Handshake (ms) | Protect Mean (us) | P95 (us) | P99 (us) | Meets Deadline |
|----------------|---------------|-------------------|----------|----------|----------------|
| kyber512+chacha20_poly1305 | 1.416 | 11.82 | 15.68 | 21.88 | YES |
| kyber512+aes256_gcm | 1.433 | 12.90 | 17.07 | 24.86 | YES |
| kyber768+chacha20_poly1305 | 2.295 | 8.30 | 10.51 | 16.25 | YES |
| kyber768+aes256_gcm | 2.287 | 12.03 | 13.06 | 20.46 | YES |

### Controller-HVAC-4

- **Type:** plc  |  **Tier:** medium  |  **CPU:** 400 MHz  |  **RAM:** 2048 KB

| Algorithm Combo | Handshake (ms) | Protect Mean (us) | P95 (us) | P99 (us) | Meets Deadline |
|----------------|---------------|-------------------|----------|----------|----------------|
| kyber512+chacha20_poly1305 | 1.400 | 12.15 | 13.33 | 17.31 | YES |
| kyber512+aes256_gcm | 1.400 | 12.44 | 13.21 | 17.52 | YES |
| kyber768+chacha20_poly1305 | 2.266 | 8.02 | 8.91 | 11.77 | YES |
| kyber768+aes256_gcm | 2.281 | 25.51 | 42.82 | 50.45 | YES |

### Controller-HVAC-5

- **Type:** plc  |  **Tier:** medium  |  **CPU:** 400 MHz  |  **RAM:** 2048 KB

| Algorithm Combo | Handshake (ms) | Protect Mean (us) | P95 (us) | P99 (us) | Meets Deadline |
|----------------|---------------|-------------------|----------|----------|----------------|
| kyber512+chacha20_poly1305 | 1.448 | 27.59 | 100.33 | 113.25 | YES |
| kyber512+aes256_gcm | 1.410 | 8.60 | 12.95 | 17.46 | YES |
| kyber768+chacha20_poly1305 | 2.283 | 8.12 | 9.48 | 15.90 | YES |
| kyber768+aes256_gcm | 2.277 | 8.45 | 9.96 | 15.94 | YES |

### Controller-HVAC-6

- **Type:** plc  |  **Tier:** medium  |  **CPU:** 400 MHz  |  **RAM:** 2048 KB

| Algorithm Combo | Handshake (ms) | Protect Mean (us) | P95 (us) | P99 (us) | Meets Deadline |
|----------------|---------------|-------------------|----------|----------|----------------|
| kyber512+chacha20_poly1305 | 1.391 | 9.48 | 14.17 | 19.53 | YES |
| kyber512+aes256_gcm | 1.392 | 8.27 | 12.48 | 13.18 | YES |
| kyber768+chacha20_poly1305 | 2.270 | 7.96 | 9.31 | 12.93 | YES |
| kyber768+aes256_gcm | 3.046 | 13.93 | 16.14 | 29.07 | YES |

### Controller-HVAC-7

- **Type:** plc  |  **Tier:** medium  |  **CPU:** 400 MHz  |  **RAM:** 2048 KB

| Algorithm Combo | Handshake (ms) | Protect Mean (us) | P95 (us) | P99 (us) | Meets Deadline |
|----------------|---------------|-------------------|----------|----------|----------------|
| kyber512+chacha20_poly1305 | 1.404 | 14.82 | 21.79 | 37.52 | YES |
| kyber512+aes256_gcm | 1.403 | 14.16 | 16.48 | 19.68 | YES |
| kyber768+chacha20_poly1305 | 2.294 | 16.61 | 26.87 | 52.89 | YES |
| kyber768+aes256_gcm | 2.302 | 14.88 | 27.86 | 30.29 | YES |

### Controller-HVAC-8

- **Type:** plc  |  **Tier:** medium  |  **CPU:** 400 MHz  |  **RAM:** 2048 KB

| Algorithm Combo | Handshake (ms) | Protect Mean (us) | P95 (us) | P99 (us) | Meets Deadline |
|----------------|---------------|-------------------|----------|----------|----------------|
| kyber512+chacha20_poly1305 | 1.425 | 14.42 | 18.99 | 25.11 | YES |
| kyber512+aes256_gcm | 1.417 | 15.40 | 26.67 | 28.81 | YES |
| kyber768+chacha20_poly1305 | 2.304 | 14.38 | 17.70 | 26.35 | YES |
| kyber768+aes256_gcm | 2.310 | 14.04 | 16.97 | 29.81 | YES |

## 4. Analysis

All algorithm combinations meet the 2000.0 ms deadline for Building Automation System.
The results demonstrate that post-quantum cryptographic protection can be applied
to this ICS scenario without violating real-time constraints.

### Key Findings

- **Fastest Handshake:** Kyber-512 + AES-256-GCM consistently shows the lowest handshake times
- **Most Consistent:** Kyber-768 variants show stable protect times with low jitter
- **All devices tested meet deadline:** Every combination operates within the 2000.0 ms requirement
