#!/usr/bin/env python3

import argparse
import os
import signal
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

GIB = 1024 ** 3
MIB = 1024 ** 2
CHUNK = 4096

stop_requested = False


def stop_handler(signum, frame):
    global stop_requested
    stop_requested = True


def main():
    parser = argparse.ArgumentParser(
        description="Generate a controlled-rate application log flood."
    )
    parser.add_argument(
        "--log-file",
        default="/var/log/myapp/flood-test.log"
    )
    parser.add_argument("--rate-gib-per-day", type=float, default=2)
    parser.add_argument("--duration-seconds", type=int, default=172800)
    parser.add_argument("--max-size-gib", type=float, default=5)
    parser.add_argument("--min-free-gib", type=float, default=10)
    args = parser.parse_args()

    if args.rate_gib_per_day <= 0 or args.duration_seconds <= 0:
        parser.error("Rate and duration must be greater than zero.")

    if args.max_size_gib <= 0 or args.min_free_gib < 0:
        parser.error("Size must be positive and minimum free space non-negative.")

    log_file = Path(args.log_file)

    if not log_file.is_file() or not os.access(log_file, os.W_OK):
        sys.exit(f"ERROR: Target must exist and be writable: {log_file}")

    rate = args.rate_gib_per_day * GIB / 86400
    max_bytes = int(args.max_size_gib * GIB)
    min_free = int(args.min_free_gib * GIB)

    def check_disk_space():
        free_bytes = os.statvfs(log_file.parent).f_bavail * os.statvfs(
            log_file.parent
        ).f_frsize
        if free_bytes < min_free:
            raise RuntimeError(
                f"Stopping: free space is below {args.min_free_gib} GiB."
            )

    check_disk_space()

    signal.signal(signal.SIGINT, stop_handler)
    signal.signal(signal.SIGTERM, stop_handler)

    generated = 0
    started = time.monotonic()
    last_report = started
    last_disk_check = started

    print(f"Target: {log_file}", flush=True)
    print(f"Rate: {args.rate_gib_per_day} GiB/day", flush=True)
    print(f"Duration: {args.duration_seconds} seconds", flush=True)
    print(f"Maximum data: {args.max_size_gib} GiB", flush=True)
    print("Starting controlled log generation...", flush=True)

    try:
        while not stop_requested and generated < max_bytes:
            elapsed = time.monotonic() - started

            if elapsed >= args.duration_seconds:
                break

            if time.monotonic() - last_disk_check >= 60:
                check_disk_space()
                last_disk_check = time.monotonic()

            amount = min(CHUNK, max_bytes - generated)

            timestamp = datetime.now(timezone.utc).isoformat()
            prefix = (
                f"[{timestamp}] INFO controlled-flood-test "
                f"sequence={generated}\t"
            ).encode()

            payload = (
                prefix
                + b"x" * max(0, amount - len(prefix) - 1)
                + b"\n"
            )[:amount]

            with log_file.open("ab", buffering=0) as output:
                output.write(payload)

            generated += len(payload)

            target_elapsed = generated / rate
            actual_elapsed = time.monotonic() - started

            if target_elapsed > actual_elapsed:
                time.sleep(min(0.25, target_elapsed - actual_elapsed))

            now = time.monotonic()
            if now - last_report >= 60:
                print(
                    f"Progress: {generated / MIB:.2f} MiB written; "
                    f"elapsed {int(now - started)} seconds",
                    flush=True
                )
                last_report = now

    except (OSError, RuntimeError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1

    elapsed = max(time.monotonic() - started, 0.001)

    print("Generator stopped.", flush=True)
    print(f"Generated: {generated} bytes ({generated / MIB:.2f} MiB)")
    print(f"Elapsed: {elapsed:.1f} seconds")
    print(f"Average rate: {generated / elapsed:.1f} bytes/second")
    print(f"End time: {datetime.now(timezone.utc).isoformat()}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
