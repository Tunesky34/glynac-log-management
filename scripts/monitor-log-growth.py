#!/usr/bin/env python3

import argparse
import fcntl
import json
import logging
import os
import socket
import tempfile
import time
from pathlib import Path

COMPRESSED_SUFFIXES = (
    ".gz",
    ".bz2",
    ".xz",
    ".zst",
    ".zip",
)

SERVER = socket.gethostname()


def atomic_write(path, content, mode=0o644):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    fd, temporary_name = tempfile.mkstemp(
        prefix=".tmp-",
        dir=str(path.parent),
        text=True,
    )

    try:
        with os.fdopen(fd, "w") as temporary_file:
            temporary_file.write(content)
            temporary_file.flush()
            os.fsync(temporary_file.fileno())

        os.chmod(temporary_name, mode)
        os.replace(temporary_name, path)

        directory_fd = os.open(path.parent, os.O_DIRECTORY)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)

    except Exception:
        if os.path.exists(temporary_name):
            os.unlink(temporary_name)
        raise


def load_json(path):
    path = Path(path)

    if not path.exists():
        return None

    with path.open("r") as file:
        return json.load(file)


def save_json(path, data):
    atomic_write(
        path,
        json.dumps(data, indent=2) + "\n",
        mode=0o600,
    )


def escape_label(value):
    return (
        str(value)
        .replace("\\", "\\\\")
        .replace("\n", "\\n")
        .replace('"', '\\"')
    )


def discover_files(active_path, include_rotated):
    active_path = Path(active_path)

    if not active_path.is_file():
        raise FileNotFoundError(
            f"Monitored log does not exist: {active_path}"
        )

    files = [active_path]

    if include_rotated:
        for candidate in active_path.parent.glob(
            active_path.name + ".*"
        ):
            if not candidate.is_file():
                continue

            if candidate.name.endswith(COMPRESSED_SUFFIXES):
                continue

            files.append(candidate)

    return files


def file_identity(file_info):
    return f"{file_info.st_dev}:{file_info.st_ino}"


def migrate_legacy_state(previous_state, log_path):
    if previous_state is None:
        return None

    # Preserve the previous implementation's state format.
    if "size" not in previous_state:
        return None

    identity = (
        f"{previous_state['device']}:"
        f"{previous_state['inode']}"
    )

    return {
        "total_growth": previous_state["total_growth"],
        "files": {
            identity: previous_state["size"]
        },
    }


def setup_logging(log_path):
    Path(log_path).parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    logging.basicConfig(
        filename=log_path,
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )


def main():
    parser = argparse.ArgumentParser(
        description="Monitor log file growth and export Prometheus metrics."
    )

    parser.add_argument(
        "--config",
        required=True,
        help="Path to the monitoring JSON configuration.",
    )

    args = parser.parse_args()

    config = load_json(args.config)

    if not config:
        raise ValueError(
            f"Configuration is missing or empty: {args.config}"
        )

    log_paths = config.get("log_files")

    if (
        not isinstance(log_paths, list)
        or not log_paths
        or not all(isinstance(item, str) and item for item in log_paths)
    ):
        raise ValueError(
            "Configuration must contain a non-empty log_files list."
        )

    state_path = Path(config["state_file"])
    metrics_path = Path(config["metrics_file"])
    monitor_log = Path(config["monitor_log"])

    include_rotated = config.get("include_rotated", True)

    setup_logging(monitor_log)

    # Prevent concurrent executions from modifying the same state.
    lock_path = state_path.with_suffix(
        state_path.suffix + ".lock"
    )
    lock_path.parent.mkdir(parents=True, exist_ok=True)

    with lock_path.open("w") as lock_file:
        fcntl.flock(lock_file, fcntl.LOCK_EX)

        previous_state = load_json(state_path)

        if previous_state is None:
            previous_state = {
                "version": 2,
                "logs": {},
            }

        # Migrate the original single-file state without resetting
        # the existing cumulative growth counter.
        if "size" in previous_state:
            if len(log_paths) != 1:
                raise ValueError(
                    "Legacy state migration supports one monitored log."
                )

            previous_state = {
                "version": 2,
                "logs": {
                    log_paths[0]: migrate_legacy_state(
                        previous_state,
                        log_paths[0],
                    )
                },
            }

        new_state = {
            "version": 2,
            "logs": {},
        }

        metric_lines = [
            "# HELP log_file_growth_bytes_total Cumulative bytes of log growth observed by the monitor.",
            "# TYPE log_file_growth_bytes_total counter",
            "# HELP log_file_size_bytes Current size of the active monitored log file.",
            "# TYPE log_file_size_bytes gauge",
            "# HELP log_growth_monitor_last_success_timestamp_seconds Unix timestamp of the last successful monitoring run.",
            "# TYPE log_growth_monitor_last_success_timestamp_seconds gauge",
        ]

        current_timestamp = time.time()

        for configured_path in log_paths:
            active_path = Path(configured_path)

            discovered = discover_files(
                active_path,
                include_rotated,
            )

            old_log_state = (
                previous_state.get("logs", {}).get(
                    configured_path
                )
            )

            # Remember whether this log had a previous baseline
            # before replacing a missing state with an empty dictionary.
            has_previous_log_state = old_log_state is not None
            old_log_state = old_log_state or {}

            old_files = old_log_state.get("files", {})
            total_growth = old_log_state.get(
                "total_growth",
                0,
            )

            new_files = {}
            growth_delta = 0
            active_size = 0

            for candidate in discovered:
                file_info = candidate.stat()
                identity = file_identity(file_info)
                current_size = file_info.st_size

                is_active = candidate == active_path

                if is_active:
                    active_size = current_size

                if identity in old_files:
                    previous_size = old_files[identity]

                    if current_size >= previous_size:
                        delta = current_size - previous_size
                    else:
                        # Same file was truncated.
                        delta = current_size

                        logging.warning(
                            "Log truncation detected: %s",
                            candidate,
                        )

                elif not has_previous_log_state:
                    # First run: establish a baseline without
                    # counting the existing file size as new growth.
                    delta = 0

                elif is_active:
                    # A newly created active file after rotation.
                    delta = current_size

                    logging.warning(
                        "New active log file detected: %s",
                        candidate,
                    )

                else:
                    # Previously unseen rotated files are baselined.
                    delta = 0

                growth_delta += delta
                new_files[identity] = current_size

            total_growth += growth_delta

            new_state["logs"][configured_path] = {
                "total_growth": total_growth,
                "files": new_files,
                "last_success": current_timestamp,
            }

            labels = (
                f'server="{escape_label(SERVER)}",'
                f'file="{escape_label(configured_path)}"'
            )

            metric_lines.extend([
                f"log_file_growth_bytes_total{{{labels}}} {total_growth}",
                f"log_file_size_bytes{{{labels}}} {active_size}",
                (
                    "log_growth_monitor_last_success_timestamp_seconds"
                    f"{{{labels}}} {current_timestamp}"
                ),
            ])

            logging.info(
                "Monitoring successful: file=%s size=%s "
                "added=%s total=%s",
                configured_path,
                active_size,
                growth_delta,
                total_growth,
            )

        metrics_content = "\n".join(metric_lines) + "\n"

        # Publish metrics first. If state saving fails, the next run
        # calculates the same cumulative value rather than losing growth.
        atomic_write(
            metrics_path,
            metrics_content,
            mode=0o644,
        )

        save_json(state_path, new_state)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        logging.exception("Log growth monitoring failed")
        raise
