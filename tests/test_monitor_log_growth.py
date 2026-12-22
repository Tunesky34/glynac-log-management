#!/usr/bin/env python3

import json
import subprocess
import tempfile
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
MONITOR_SCRIPT = PROJECT_ROOT / "scripts/monitor-log-growth.py"


class LogGrowthMonitorTests(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        self.root = Path(self.temp_dir.name)
        self.log_dir = self.root / "logs"
        self.log_dir.mkdir()

        self.log_file = self.log_dir / "flood-test.log"
        self.state_file = self.root / "state.json"
        self.metrics_file = self.root / "log_growth.prom"
        self.monitor_log = self.root / "monitor.log"
        self.config_file = self.root / "monitor.json"

        self.write_config()

    def write_config(self):
        config = {
            "log_files": [str(self.log_file)],
            "include_rotated": True,
            "state_file": str(self.state_file),
            "metrics_file": str(self.metrics_file),
            "monitor_log": str(self.monitor_log),
        }

        self.config_file.write_text(json.dumps(config))

    def run_monitor(self, env=None):
        result = subprocess.run(
            [
                "python3",
                str(MONITOR_SCRIPT),
                "--config",
                str(self.config_file),
            ],
            capture_output=True,
            text=True,
            env=env,
        )

        self.assertEqual(
            result.returncode,
            0,
            f"Monitor failed:\n{result.stdout}\n{result.stderr}",
        )

    def metric_value(self, metric_name):
        self.assertTrue(
            self.metrics_file.exists(),
            "Metrics file was not created.",
        )

        for line in self.metrics_file.read_text().splitlines():
            if line.startswith(metric_name + "{"):
                return float(line.rsplit(" ", 1)[1])

        self.fail(f"Metric not found: {metric_name}")

    def test_first_run_establishes_baseline(self):
        self.log_file.write_bytes(b"A" * 100)

        self.run_monitor()

        self.assertEqual(
            self.metric_value("log_file_growth_bytes_total"),
            0,
        )
        self.assertEqual(
            self.metric_value("log_file_size_bytes"),
            100,
        )

    def test_new_growth_is_counted(self):
        self.log_file.write_bytes(b"A" * 100)
        self.run_monitor()

        with self.log_file.open("ab") as log:
            log.write(b"B" * 50)

        self.run_monitor()

        self.assertEqual(
            self.metric_value("log_file_growth_bytes_total"),
            50,
        )
        self.assertEqual(
            self.metric_value("log_file_size_bytes"),
            150,
        )

    def test_rotation_tracks_old_and_new_files(self):
        self.log_file.write_bytes(b"A" * 100)
        self.run_monitor()

        rotated_file = self.log_dir / "flood-test.log.1"
        self.log_file.rename(rotated_file)

        self.log_file.write_bytes(b"B" * 20)

        with rotated_file.open("ab") as log:
            log.write(b"C" * 30)

        self.run_monitor()

        self.assertEqual(
            self.metric_value("log_file_growth_bytes_total"),
            50,
        )
        self.assertEqual(
            self.metric_value("log_file_size_bytes"),
            20,
        )

    def test_truncation_counts_new_content(self):
        self.log_file.write_bytes(b"A" * 100)
        self.run_monitor()

        self.log_file.write_bytes(b"B" * 25)
        self.run_monitor()

        self.assertEqual(
            self.metric_value("log_file_growth_bytes_total"),
            25,
        )
        self.assertEqual(
            self.metric_value("log_file_size_bytes"),
            25,
        )

    def test_legacy_state_is_migrated_without_losing_growth_total(self):
        self.log_file.write_bytes(b"A" * 100)
        file_info = self.log_file.stat()

        legacy_state = {
            "size": 100,
            "inode": file_info.st_ino,
            "device": file_info.st_dev,
            "total_growth": 110100480,
            "last_success": 1797630218.6865287,
        }
        self.state_file.write_text(json.dumps(legacy_state))

        self.run_monitor()

        self.assertEqual(
            self.metric_value("log_file_growth_bytes_total"),
            110100480,
        )
        self.assertEqual(
            self.metric_value("log_file_size_bytes"),
            100,
        )

        migrated_state = json.loads(self.state_file.read_text())
        self.assertEqual(migrated_state["version"], 2)

        log_state = migrated_state["logs"][str(self.log_file)]
        self.assertEqual(log_state["total_growth"], 110100480)
        self.assertEqual(
            log_state["files"][f"{file_info.st_dev}:{file_info.st_ino}"],
            100,
        )

    def test_compressed_rotated_files_are_ignored(self):
        self.log_file.write_bytes(b"A" * 100)
        self.run_monitor()

        compressed_file = self.log_dir / "flood-test.log.1.gz"
        compressed_file.write_bytes(b"Z" * 500)

        self.run_monitor()

        self.assertEqual(
            self.metric_value("log_file_growth_bytes_total"),
            0,
        )

    def test_journald_baseline_and_growth(self):
        import os
        self.log_file.write_bytes(b"A" * 100)

        import_dir = self.root / "bin"
        import_dir.mkdir()

        usage_file = self.root / "journal-usage.txt"
        usage_file.write_text(
            "Archived and active journals take up 19.2M in the file system."
        )

        mock_journalctl = import_dir / "journalctl"
        mock_journalctl.write_text(
            "#!/bin/sh\ncat \"$JOURNAL_USAGE_FILE\"\n"
        )
        mock_journalctl.chmod(0o755)

        config = json.loads(self.config_file.read_text())
        config["journald_monitoring_enabled"] = True
        self.config_file.write_text(json.dumps(config))

        env = os.environ.copy()
        env["PATH"] = f"{import_dir}:/usr/bin:/bin"
        env["JOURNAL_USAGE_FILE"] = str(usage_file)

        self.run_monitor(env=env)

        self.assertEqual(
            self.metric_value("journald_disk_usage_growth_bytes_total"),
            0,
        )

        usage_file.write_text(
            "Archived and active journals take up 20.2M in the file system."
        )

        self.run_monitor(env=env)

        self.assertEqual(
            self.metric_value("journald_disk_usage_growth_bytes_total"),
            1048576,
        )
if __name__ == "__main__":
    unittest.main(verbosity=2)
