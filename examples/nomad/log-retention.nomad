job "log-retention-demo" {
  datacenters = ["dc1"]
  type = "batch"

  group "workers" {
    task "worker" {
      driver = "raw_exec"

      config {
        command = "/bin/sh"
        args = ["-c", "echo 'Nomad log retention test'; sleep 10"]
      }

      logs {
        max_files = 5
        max_file_size = 20
        disabled = false
      }

      resources {
        cpu = 100
        memory = 128
      }
    }
  }
}
