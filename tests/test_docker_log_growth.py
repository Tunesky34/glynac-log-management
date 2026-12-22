import json, subprocess, sys, tempfile, unittest
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "scripts/monitor-log-growth.py"

class DockerLogGrowthTest(unittest.TestCase):
    def test_growth_and_new_container(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            old = t / "c/old/old-json.log"
            old.parent.mkdir(parents=True)
            old.write_text("x" * 100)
            (t / "app.log").write_text("x")
            (t / "cfg.json").write_text(json.dumps({
                "log_files": [str(t / "app.log")],
                "state_file": str(t / "state.json"),
                "metrics_file": str(t / "m.prom"),
                "monitor_log": str(t / "mon.log"),
                "docker_log_monitoring_enabled": True,
                "docker_containers_dir": str(t / "c"),
            }))
            run = [sys.executable, str(SCRIPT), "--config", str(t / "cfg.json")]
            subprocess.run(run, check=True)

            with old.open("a") as f:
                f.write("y" * 50)
            new = t / "c/new/new-json.log"
            new.parent.mkdir()
            new.write_text("z" * 70)
            subprocess.run(run, check=True)

            logs = json.loads((t / "state.json").read_text())["logs"]
            self.assertEqual(logs[str(old)]["total_growth"], 50)
            self.assertEqual(logs[str(new)]["total_growth"], 70)

if __name__ == "__main__":
    unittest.main()
