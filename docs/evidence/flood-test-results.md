# 48-hour flood test results

Run: 22 Dec 12:12:56 UTC to 24 Dec 12:12:56 UTC 2026, AWS Lightsail, Ubuntu 24.04, 2 GiB/day.

| Measure | Before (22 Dec 14:02 UTC)* | After (24 Dec 12:18 UTC) |
|---|---:|---:|
| Active log | 18.9 MiB | 6.6 MiB |
| Rotated logs | 62.0 MiB | 62.8 MiB |
| /var/log/myapp | 81M | 70M |
| /var/log total | 103M | 114M |
| Disk free | 73G | 73G |

*Taken 1h 49m after the start.

- Growth counter: 195,728,263 (start) to 4,490,695,559 (end) = 4,294,967,296 bytes.
- LogGrowingTooFast became active at 23 Dec 00:01:36 UTC.
- Retention stayed at seven rotated files.
- The generated data compresses far better than typical real logs.
