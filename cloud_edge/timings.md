# CPU blur measurements

Both runs used the Appendix B 4096 × 4096 image for SP23-BCS-114, four OpenMP threads, static scheduling and g++ -O3 -std=c++17 -fopenmp. The steady clock measures the loop only.

| Location | Compute seconds | Input transfer seconds |
|---|---:|---:|
| Local Windows laptop | 0.0263764 | 0 |
| Google Compute Engine e2-micro, Debian 12, us-central1-a | 0.349826 | 183.0883668 |

The VM was accessed directly over SSH. The source was uploaded and compiled separately. A stopwatch around scp measured transfer of image.raw (16,777,216 bytes), including connection setup. Download time was excluded. Both cpu.raw outputs had SHA-256 41d2a0b01ca70a458abaf4a4f89024d7ac725d0bbfab4a068cd6d9e1c735b2e6.
