# Glynac Log Management and Growth Monitoring

Reusable Ansible automation for controlled log rotation, retention, growth monitoring, Prometheus metrics and alerting on Linux servers.

## 1. Project Overview

Log files can grow continuously and consume server storage if they are not properly managed. Uncontrolled log growth can cause disk exhaustion, application failures and operational downtime.

This project provides a reusable log-management solution designed to:

- Rotate application logs automatically.
- Retain a controlled number of rotated log files.
- Compress older rotated logs.
- Monitor configured log-file growth.
- Export custom metrics for Prometheus.
- Detect excessive log growth and monitoring failures.
- Deploy configurations using Ansible.
- Support different server profiles, including gateway, worker and database servers.
- Demonstrate safe configuration management and repeatable deployment.

The project is currently validated in an Ubuntu laboratory environment.

## 2. Project Objectives

The main objectives are:

1. Prevent uncontrolled growth of configured application logs.
2. Monitor individual log files and cumulative growth.
3. Provide visibility through Prometheus metrics.
4. Alert on excessive growth and monitoring failures.
5. Automate deployment through Ansible.
6. Support safe, repeatable configuration changes.
7. Provide operational guidance for different server roles.
8. Validate rotation and monitoring through controlled log-generation testing.

## 3. Implemented Functionality

### 3.1 Application log rotation

The project uses logrotate to manage the application test log:

`/var/log/myapp/flood-test.log`

The current lab policy includes:

- Daily rotation.
- A 60 MB maximum-size rotation trigger.
- Seven retained rotated copies.
- Compression of older rotated files.
- Delayed compression of the most recent rotated file.
- Automatic recreation of the active log with defined ownership and permissions.

The application log is checked by a systemd timer every minute.

**Important:** The maximum-size setting is a rotation trigger, not a strict hard cap. The active log may temporarily exceed the configured threshold between rotation checks.

### 3.2 Growth monitoring

The monitoring script tracks these configured files:

- `/var/log/myapp/flood-test.log`
- `/var/log/syslog`
- `/var/log/auth.log`

The script:

- Tracks individual file sizes.
- Calculates cumulative growth.
- Handles file rotation and truncation.
- Tracks uncompressed rotated copies.
- Maintains monitoring state.
- Exports Prometheus-compatible metrics.

Ubuntu's existing rsyslog logrotate policy manages `/var/log/syslog` and `/var/log/auth.log`. The project does not introduce a duplicate rotation policy for these system logs.

The project also monitors its own monitoring log through its separate logrotate configuration.

Compressed rotated files are excluded from growth tracking. Writes occurring after a rotated file has been compressed or removed cannot be counted by the monitoring script.

The project does not automatically monitor every file under `/var/log`.

### 3.3 Optional integrations

The following features are available but disabled by default:

| Feature | Default | Purpose |
|---|---|---|
| Application log rotation | Enabled | Rotates configured application test log |
| Growth monitoring | Enabled | Tracks configured log-file growth |
| Journald configuration | Disabled | Applies reviewed journald storage limits |
| Docker logging configuration | Disabled | Configures Docker log rotation |
| Prometheus rules deployment | Disabled | Deploys project alert rules |

Docker automation safely merges logging settings into an existing `daemon.json` configuration, preserving unrelated settings.

Applying Docker daemon configuration changes may restart Docker. The configured logging options apply to newly created containers; existing containers must be recreated to use the new limits.

### 3.4 Nomad and pgBackRest examples

The repository includes reference configurations for:

- Nomad task log retention.
- pgBackRest logging.

These are examples for deployment planning. They have not been runtime-tested on the current laboratory VM and are not automatically deployed or monitored by the current monitoring script.

### 3.5 Important limitations

The current monitoring implementation does not automatically monitor:

- Journald journal files.
- Docker JSON log files.
- Nomad allocation logs.
- PostgreSQL logs.
- pgBackRest logs.

These sources require additional configuration and integration before they can be treated as monitored log sources.

Do not apply laboratory configurations blindly to production systems.

## 4. Architecture

```text
                       Linux Server
                            |
              +-------------+-------------+
              |             |             |
              v             v             v
         Application      Syslog       Auth Logs
           Test Log
              |             |             |
              +-------------+-------------+
                            |
                            v
                     Growth Monitor
                            |
                  +---------+---------+
                  |                   |
                  v                   v
             State File         Prometheus Metrics
                                      |
                                      v
                              Node Exporter
                             Textfile Collector
                                      |
                                      v
                                 Prometheus
                                      |
                                      v
                                 Alert Rules
                                      |
                                      v
                              Alertmanager
                               (Optional)

        Application Test Log
                 |
                 v
              Logrotate
                 |
                 v
          Rotated Log Files

                  Ansible Controller
                          |
                          v
                Reusable Ansible Role
                          |
             +------------+------------+
             |            |            |
             v            v            v
          Gateway       Worker      Database
```

### Component responsibilities

**Logrotate**

- Rotates the configured application test log.
- Uses a 60 MB maximum-size trigger in the current lab deployment.
- Retains seven rotated copies.
- Compresses older rotated logs.
- Runs through a systemd timer every minute.

**Growth monitoring script**

- Checks configured log files.
- Tracks cumulative growth.
- Tracks current file size.
- Handles rotation and truncation.
- Maintains monitoring state.
- Writes Prometheus-compatible metrics.

**systemd**

Schedules monitoring and rotation services.

Current schedules:

- Monitoring: every minute.
- Log rotation: every minute.

**Node Exporter**

Exposes custom metrics through its textfile collector.

**Prometheus**

Scrapes the metrics and evaluates configured alert rules.

**Alertmanager**

Provides optional alert routing and notification functionality.

**Ansible**

Deploys the monitoring script, configuration files, systemd units and optional logging configuration.

## 5. Technologies Used

| Technology | Purpose |
|---|---|
| Ubuntu Linux | Laboratory and deployment operating system |
| Python 3 | Log-growth monitoring and controlled generation |
| Ansible | Configuration management and automation |
| logrotate | Log rotation, retention and compression |
| systemd | Services and scheduled timers |
| Prometheus | Metrics collection and alert evaluation |
| Node Exporter | Custom metric exposure |
| Alertmanager | Optional alert notification routing |
| Docker | Optional container logging configuration |
| Bash | Administration and validation |

## 6. Supported Log Sources

| Log source | Current status | Notes |
|---|---|---|
| Application test log | Implemented | Monitored and rotated by the project |
| Syslog | Implemented | Monitored; Ubuntu manages rotation |
| Authentication log | Implemented | Monitored; Ubuntu manages rotation |
| systemd journal | Optional configuration | Journal file growth is not monitored |
| Docker container logs | Optional configuration | Container growth is not monitored |
| PostgreSQL logs | Not integrated | Requires database-specific configuration |
| pgBackRest logs | Reference example | Not runtime-tested |
| Nomad task logs | Reference example | Not runtime-tested |
| Reverse proxy logs | Not integrated | Requires additional configuration |

Do not interpret a listed integration consideration as an automatically monitored log source.

## 7. Repository Structure

```text
.
├── .gitignore
├── LICENSE
├── README.md
├── docs/
│   ├── lab-evidence.md
│   └── runbook.md
├── examples/
│   ├── nomad/
│   │   └── log-retention.nomad
│   └── pgbackrest/
│       └── logging.conf
├── logrotate/
│   └── myapp
├── monitoring/
│   ├── alertmanager/
│   │   └── alertmanager.yml
│   ├── monitor.json.example
│   ├── prometheus.yaml
│   ├── rules/
│   │   └── log-growth.yml
│   └── systemd/
│       ├── log-growth-monitor.service
│       ├── log-growth-monitor.timer
│       ├── logrotate-myapp.service
│       └── logrotate-myapp.timer
├── scripts/
│   ├── generate-log-flood.py
│   └── monitor-log-growth.py
├── tests/
│   ├── log-growth.test.yml
│   └── test_monitor_log_growth.py
└── ansible/
    ├── ansible.cfg
    ├── inventory/
    │   ├── hosts.yml
    │   ├── hosts.example.yml
    │   └── group_vars/
    │       ├── gateway.yml
    │       ├── worker.yml
    │       └── database.yml
    ├── playbooks/
    │   └── site.yml
    └── roles/
        └── log_management/
            ├── defaults/
            ├── handlers/
            ├── meta/
            ├── tasks/
            └── templates/
```

### Directory explanation

- `ansible/`: Inventory, playbooks, role defaults, tasks and templates.
- `docs/`: Operational documentation and deployment runbook.
- `examples/`: Reference configurations for additional logging systems.
- `logrotate/`: Example logrotate configuration.
- `monitoring/`: Prometheus rules, monitoring configuration and systemd templates.
- `scripts/`: Monitoring and controlled log-generation scripts.
- `tests/`: Python unit tests and Prometheus rule tests.

Runtime state, metrics and system configuration are stored outside the repository.

## 8. Prerequisites

### Ansible controller

- Python 3.
- Ansible Core 2.14 or later.
- SSH access for remote hosts.
- Sudo or privilege escalation permissions.
- Access to target Linux servers.

### Managed servers

- Ubuntu 24.04 or a compatible systemd-based Linux distribution.
- Python 3.
- logrotate.
- Sufficient disk capacity.
- Appropriate permissions for monitored log files.

### Monitoring infrastructure

For full metrics and alerting functionality:

- Prometheus.
- Prometheus Node Exporter.
- Node Exporter textfile collector enabled.
- `promtool` for rule validation.
- Alertmanager if notifications are required.

### Network considerations

| Port | Purpose |
|---|---|
| 22 | SSH administration |
| 9100 | Node Exporter metrics |
| 9090 | Prometheus web interface and API |

Restrict monitoring and administration ports to trusted management networks.

## 9. Installation

Clone the repository:

```bash
git clone https://github.com/Tunesky34/glynac-log-management.git
cd glynac-log-management
```

Review the role defaults:

```bash
cat ansible/roles/log_management/defaults/main.yml
```

Review the inventory:

```bash
cat ansible/inventory/hosts.yml
```

The supplied inventory is configured for the localhost laboratory environment.

For remote deployments, use `hosts.example.yml` as a starting point and replace example addresses with actual server details.

Configure SSH authentication and privilege escalation before deployment.

## 10. Quick Start

### 10.1 Validate the Ansible playbook

```bash
ANSIBLE_CONFIG=ansible/ansible.cfg \
ansible-playbook \
  -i ansible/inventory/hosts.yml \
  ansible/playbooks/site.yml \
  --syntax-check
```

### 10.2 Review proposed changes

```bash
ANSIBLE_CONFIG=ansible/ansible.cfg \
ansible-playbook \
  -i ansible/inventory/hosts.yml \
  ansible/playbooks/site.yml \
  --check --diff
```

### 10.3 Deploy

```bash
ANSIBLE_CONFIG=ansible/ansible.cfg \
ansible-playbook \
  -i ansible/inventory/hosts.yml \
  ansible/playbooks/site.yml
```

For remote deployments, specify the appropriate inventory and privilege escalation settings.

Back up existing configurations before deployment.

## 11. Configuration

The main configuration file is:

`ansible/roles/log_management/defaults/main.yml`

### 11.1 Feature switches

| Variable | Default | Description |
|---|---|---|
| `log_management_enabled` | true | Enables the role |
| `logrotate_enabled` | true | Enables log rotation |
| `journald_enabled` | false | Enables journald configuration |
| `docker_logging_enabled` | false | Enables Docker logging configuration |
| `log_growth_monitor_enabled` | true | Enables growth monitoring |
| `prometheus_rules_enabled` | false | Enables Prometheus rule deployment |

### 11.2 Important settings

| Setting | Current lab configuration | Purpose |
|---|---|---|
| Application log rotation | Enabled | Rotates the test log |
| Rotation threshold | 60 MB | Maximum-size trigger |
| Retention | 7 copies | Number of retained rotations |
| Rotation timer | 1 minute | Checks for rotation |
| Monitoring timer | 1 minute | Checks configured log files |
| Docker log size | 50 MB | Optional Docker logging limit |
| Docker log files | 5 | Optional Docker retention |
| Journald storage | 500 MB example | Optional journald limit |
| Growth alert threshold | 1 GiB/24 hours | Detects excessive growth |
| Stale monitor threshold | 180 seconds | Detects monitoring failure |

Values in the role defaults and individual server profiles may differ. Review the effective configuration before deployment.

Journald and Docker settings are not automatically applied while their feature switches are disabled.

### 11.3 Monitored files

The current lab monitoring configuration includes:

```json
{
  "log_files": [
    "/var/log/myapp/flood-test.log",
    "/var/log/syslog",
    "/var/log/auth.log"
  ]
}
```

The monitoring script also tracks uncompressed rotated copies.

Before adding another file, review:

- Ownership.
- Permissions.
- File path.
- Expected log volume.
- Rotation policy.
- Retention requirements.

### 11.4 Runtime configuration

The role deploys its configuration and runtime files outside the repository.

See Section 14 for runtime paths.

## 12. Server Profiles

The repository includes three example server profiles:

- Gateway.
- Worker.
- Database.

They are defined under:

`ansible/inventory/group_vars/`

These profiles provide starting points for server-specific configuration. They do not automatically discover or monitor every service log.

### 12.1 Gateway profile

A gateway may host:

- Reverse proxies.
- API gateways.
- Authentication services.
- Web applications.
- Request routing components.

Review:

**Gateway application logs**

Identify application access, error and diagnostic logs. Confirm their owners and whether they are written to files or journald.

**Reverse proxy logs**

Review access and error logs separately. High request volumes can create significant log growth.

**Authentication logs**

Security and authentication events may have different retention requirements. Avoid aggressive deletion of records needed for investigations.

**Request volume**

Estimate normal and peak request rates to determine suitable rotation thresholds.

**Disk capacity**

Review available storage and the space needed for active logs and rotated copies.

**Rotation and retention**

Adjust rotation size, frequency and retention to match traffic volume, operational requirements and security policy.

The gateway profile provides starting values for journald, Docker and retention. Optional features must be enabled and reviewed before they take effect.

### 12.2 Worker profile

Worker servers may host:

- Docker containers.
- Nomad tasks.
- Background processing services.
- Queue consumers.
- Scheduled jobs.
- Data-processing workloads.

Review:

**Docker container logging**

Identify the logging driver and determine whether container logs are written to JSON files, journald or another destination.

The project provides optional Docker daemon logging configuration. It safely merges logging settings into existing JSON configuration while preserving unrelated settings.

Changes may restart Docker. Existing containers must be recreated to inherit updated logging options.

**Nomad task logging**

Nomad task log retention can be configured in job specifications using the `logs` block:

```hcl
logs {
  max_files     = 5
  max_file_size = 20
  disabled      = false
}
```

These settings control task stdout/stderr retention in Nomad allocation directories.

Do not apply the project's application logrotate policy to Nomad-managed allocation logs.

The repository contains a reference Nomad job example. It has not been runtime-tested on the current lab VM.

**Background worker logs**

Identify the output of queue consumers, scheduled jobs and background services.

**High-volume application output**

Estimate normal and peak output per workload. Consider repeated errors, retry loops and excessive debug logging.

**Container storage budgets**

Determine acceptable storage per container and review logging limits alongside host-level disk capacity.

### 12.3 Database profile

Database servers require additional care because logs support troubleshooting, auditing, backup verification and recovery.

Review:

**PostgreSQL log paths**

Identify PostgreSQL logging configuration, including:

- `log_directory`
- `log_filename`
- `logging_collector`
- `log_rotation_age`
- `log_rotation_size`

Do not assume PostgreSQL logs are stored under `/var/log/postgresql` on every installation.

**pgBackRest logs**

Identify where pgBackRest writes operational logs and how backup execution is recorded.

The repository contains an example logging configuration. It has not been runtime-tested on the current lab VM.

**Backup operations**

Backup logs may be essential when investigating failed or incomplete backups.

Ensure log management does not remove evidence needed to verify backup and restore operations.

**Database diagnostics**

Database logs may be required to investigate slow queries, connection problems, replication failures and recovery incidents.

Coordinate retention with database administrators and operational requirements.

**Protecting backup data**

Never apply generic cleanup rules to database backup repositories.

Do not rotate, delete or modify database backup data using the project's application-log policy.

The database profile provides example starting values for journald, Docker and retention. Review actual requirements before enabling optional features.

### 12.4 Profile selection

The inventory groups are:

```text
gateway
worker
database
```

Review the corresponding group variables:

```bash
cat ansible/inventory/group_vars/gateway.yml
cat ansible/inventory/group_vars/worker.yml
cat ansible/inventory/group_vars/database.yml
```

Change profile values according to actual workload characteristics and available disk capacity.

Do not enable optional logging features until their configuration has been reviewed on the target host.

## 13. Monitoring and Alerting

### 13.1 Exported metrics

The monitoring script exports:

| Metric | Description |
|---|---|
| `log_file_growth_bytes_total` | Cumulative growth detected for a monitored log |
| `log_file_size_bytes` | Current monitored file size |
| `log_growth_monitor_last_success_timestamp_seconds` | Timestamp of the last successful monitoring run |

Metrics are written to:

`/var/lib/prometheus/node-exporter/log_growth.prom`

The Node Exporter textfile collector must be configured to read the matching directory.

### 13.2 Prometheus rules

The project includes four alert rules.

| Alert | Purpose |
|---|---|
| `LogGrowingTooFast` | Detects excessive log growth over 24 hours |
| `LogGrowthMonitorStale` | Detects monitoring that has stopped updating |
| `LogGrowthMonitorMissing` | Detects missing monitoring success metrics |
| `LogGrowthTestAlert` | Provides a laboratory alert test |

The growth threshold is greater than 1 GiB over 24 hours.

The stale-monitor threshold is three minutes.

The laboratory test alert uses a threshold of 20 MiB over five minutes.

Review the rules before deployment and adjust them to match the environment.

Validate:

```bash
promtool check rules monitoring/rules/log-growth.yml
```

Test:

```bash
promtool test rules tests/log-growth.test.yml
```

Deploying a rule file does not automatically update the existing Prometheus `rule_files` configuration. Review and configure that separately.

Alertmanager receivers must also be configured separately if notifications are required.

## 14. Runtime Paths

The Ansible role deploys runtime files outside the repository.

| Purpose | Runtime path |
|---|---|
| Monitoring script | `/opt/glynac-log-management/scripts/monitor-log-growth.py` |
| Monitoring configuration | `/etc/log-growth-monitor/monitor.json` |
| Logrotate configuration | `/etc/log-growth-monitor/logrotate.conf` |
| Monitoring state | `/var/lib/log-growth-monitor/state.json` |
| Logrotate state | `/var/lib/log-growth-monitor/logrotate.status` |
| Prometheus metrics | `/var/lib/prometheus/node-exporter/log_growth.prom` |
| Monitoring log | `/var/log/log-growth-monitor/monitor.log` |
| Monitor service | `log-growth-monitor.service` |
| Monitor timer | `log-growth-monitor.timer` |
| Rotation service | `logrotate-myapp.service` |
| Rotation timer | `logrotate-myapp.timer` |

Runtime state, metrics and logs must not be committed to the source repository.

## 15. Testing and Validation

### 15.1 Python unit tests

Run:

```bash
python3 -m unittest discover -s tests -p 'test_*.py' -v
```

The test suite validates:

1. Initial baseline creation.
2. New log growth detection.
3. Rotation tracking.
4. Truncation handling.
5. Legacy state migration.
6. Ignoring compressed rotated files.

### 15.2 Python compilation

```bash
python3 -m py_compile scripts/monitor-log-growth.py
python3 -m py_compile scripts/generate-log-flood.py
```

### 15.3 Ansible syntax

```bash
ANSIBLE_CONFIG=ansible/ansible.cfg \
ansible-playbook \
  -i ansible/inventory/hosts.yml \
  ansible/playbooks/site.yml \
  --syntax-check
```

### 15.4 Prometheus rules

```bash
promtool check rules monitoring/rules/log-growth.yml
```

### 15.5 Prometheus rule tests

```bash
promtool test rules tests/log-growth.test.yml
```

### 15.6 Logrotate configuration

```bash
sudo logrotate -d /etc/log-growth-monitor/logrotate.conf
```

### 15.7 Ansible idempotency

Run the playbook twice:

```bash
ANSIBLE_ROLES_PATH="$PWD/ansible/roles" \
ansible-playbook \
  -i ansible/inventory/hosts.yml \
  ansible/playbooks/site.yml -K
```

The second application should report:

```text
changed=0
failed=0
```

This demonstrates that the role can be safely reapplied without repeatedly changing the managed configuration.

### 15.8 Docker configuration

Docker logging configuration is optional.

Enable it for a controlled lab deployment:

```bash
ANSIBLE_ROLES_PATH="$PWD/ansible/roles" \
ansible-playbook \
  -i ansible/inventory/hosts.yml \
  ansible/playbooks/site.yml \
  -K -e docker_logging_enabled=true
```

Verify the logging driver:

```bash
sudo docker info --format '{{.LoggingDriver}}'
```

Inspect the daemon configuration:

```bash
sudo cat /etc/docker/daemon.json
```

Review the configuration before applying changes because Docker daemon updates may restart Docker.

## 16. Controlled Log Flood and 48-Hour Acceptance Test

The repository includes:

`scripts/generate-log-flood.py`

The Python script generates controlled test log output with configurable rate, duration, maximum generated data and minimum free disk space.

### 16.1 Safety requirements

Run the test only on a disposable or approved laboratory server.

Before starting:

- Confirm the target is the test log, not a production application log.
- Check available disk space.
- Review generator settings.
- Confirm log rotation is enabled.
- Confirm monitoring is active.
- Confirm metrics are being updated.
- Ensure the test cannot exhaust the host's disk.

The generator supports:

- A configurable generation rate.
- A configurable duration.
- A maximum generated-data limit.
- A minimum free-space safeguard.
- Graceful handling of termination signals.
- Reopening the active log during generation so it can continue after rotation.

### 16.2 Current laboratory test configuration

The current 48-hour test was started with:

```bash
sudo systemd-run \
  --unit=glynac-flood-test-2 \
  --description="Glynac 48-hour controlled log flood test" \
  /usr/bin/python3 /home/ubuntu/projects/glynac-log-management/scripts/generate-log-flood.py \
  --log-file /var/log/myapp/flood-test.log \
  --rate-gib-per-day 2 \
  --duration-seconds 172800 \
  --max-size-gib 5 \
  --min-free-gib 10
```

Configuration:

| Setting | Value |
|---|---|
| Generation rate | 2 GiB/day |
| Duration | 48 hours |
| Expected generated data | Approximately 4 GiB |
| Maximum generated data | 5 GiB |
| Minimum free disk space | 10 GiB |
| Target | `/var/log/myapp/flood-test.log` |

The systemd transient service allows the generator to continue independently of an SSH session.

### 16.3 Acceptance procedure

1. Deploy the project to an isolated laboratory host.
2. Record initial disk usage and available space.
3. Record initial active log size.
4. Record the monitoring metric baseline.
5. Start controlled log generation.
6. Keep monitoring and rotation timers active.
7. Check that metrics continue updating.
8. Inspect rotation and retention behaviour.
9. Review Prometheus alert states.
10. Record service failures, missing metrics or unexpected disk growth.
11. Stop the generator at the planned end.
12. Verify monitoring and rotation services remain healthy.
13. Record final disk usage, log sizes, rotated files and alert status.

### 16.4 Acceptance criteria

| Area | Expected result |
|---|---|
| Monitoring | Successful metric updates throughout the test |
| Rotation | Configured rotation policy remains functional |
| Retention | Retained copies remain within configured limits |
| Disk usage | No uncontrolled disk exhaustion |
| Metrics | Prometheus receives valid custom metrics |
| Alerting | Relevant alert rules evaluate correctly |
| Service health | Monitoring and required services remain operational |
| Recovery | Normal operation continues after generation stops |

The 60 MB rotation setting is a trigger, not an absolute maximum file size.

The 1 GiB/24-hour growth alert should be evaluated over its full observation window. The separate 20 MiB/5-minute test alert may not fire at the configured 2 GiB/day generation rate; it has been tested independently using a temporarily lowered threshold.

### 16.5 Test evidence

Record:

- Start and finish timestamps.
- Generator configuration.
- Initial and final disk usage.
- Initial and final log sizes.
- Rotation evidence.
- Prometheus metric observations.
- Alert observations.
- Monitoring service logs.
- Any failures and corrective actions.

**Current status:** The controlled 48-hour test is in progress. Initial validation has confirmed that the generator remains active after rotation, the active log is recreated, older rotated files are compressed, Prometheus growth metrics remain available, and monitoring freshness metrics are being exported. The complete 48-hour acceptance test has not yet passed.

## 17. Break/Fix Demonstrations

### 17.1 Log rotation

In an isolated laboratory:

1. Temporarily disable the project's logrotate configuration.
2. Confirm the monitoring script continues collecting metrics.
3. Restore the rotation configuration.
4. Validate it with logrotate.
5. Use an isolated test file to demonstrate rotation and recovery.

The laboratory has demonstrated successful rotation of the application test log and continued log generation after rotation.

### 17.2 Docker logging configuration

Use a disposable container and review existing Docker daemon configuration before making changes.

The current role safely merges logging settings into existing `daemon.json` configuration while preserving unrelated settings.

Docker daemon changes may require a controlled restart. Existing containers must be recreated to use updated logging options.

Preserve container volumes and application data.

### 17.3 Prometheus alert

The laboratory test temporarily lowered the test alert threshold to demonstrate alert firing.

New log growth caused `LogGrowthTestAlert` to enter the firing state.

The original 20 MiB/5-minute threshold was subsequently restored and validated.

Do not leave temporary test thresholds in the final configuration.

## 18. Troubleshooting

### Monitoring timer

```bash
systemctl status log-growth-monitor.timer
systemctl status log-growth-monitor.service
```

### Rotation timer

```bash
systemctl status logrotate-myapp.timer
systemctl status logrotate-myapp.service
```

### Monitoring output

```bash
sudo tail -n 50 /var/log/log-growth-monitor/monitor.log
```

### Metrics

```bash
sudo cat /var/lib/prometheus/node-exporter/log_growth.prom
```

### Logrotate validation

```bash
sudo logrotate -d /etc/log-growth-monitor/logrotate.conf
```

### Prometheus alerts

```bash
curl -s http://localhost:9090/api/v1/alerts | python3 -m json.tool
```

### Disk usage

```bash
df -h
sudo du -sh /var/log/*
```

Investigate excessive growth before deleting or compressing files.

## 19. Operational Considerations

- Assign an owner to every monitored log.
- Monitor disk capacity and available storage.
- Review retention according to operational requirements.
- Keep backup data separate from application-log rotation.
- Confirm the Node Exporter textfile collector is enabled.
- Confirm Prometheus loads the intended alert rules.
- Configure Alertmanager receivers separately if notifications are required.
- Back up existing configuration before deployment.
- Review Docker daemon configuration before enabling Docker logging automation.
- Remember that Docker logging limits apply to newly created containers.
- Do not apply journald limits without reviewing host requirements.
- Compressed rotated files are excluded from late-write tracking.
- Avoid duplicate rotation policies for system-managed logs.
- Do not apply generic log cleanup rules to database backup repositories.
- Review optional integrations before enabling them in production.

## 20. Operational Runbook

The detailed operational runbook is available here:

`docs/runbook.md`

It covers:

- Prerequisites.
- Installation.
- Ansible inventory.
- Configuration.
- Deployment.
- Verification.
- Troubleshooting.
- Rollback and data protection.

## 21. Limitations and Future Improvements

The current implementation is a reusable foundation, not a complete integration with every logging system.

Known limitations:

- The monitoring script currently monitors the application test log, syslog and auth.log.
- Journald journal-file growth is not monitored.
- PostgreSQL and pgBackRest log discovery and monitoring are not implemented.
- Nomad allocation log monitoring is not implemented.
- Docker configuration is optional and disabled by default.
- Docker container log growth is not included in the current monitoring metrics.
- Journald configuration is optional and disabled by default.
- Prometheus rule deployment is optional and disabled by default.
- Compressed rotated files are excluded from late-write tracking.
- Alertmanager notification receivers require separate configuration.
- The complete 48-hour acceptance test must finish before it can be marked as passed.

Potential future improvements:

- PostgreSQL and pgBackRest monitoring integration.
- Nomad allocation log monitoring.
- Docker container log monitoring.
- Journald growth monitoring.
- Per-server growth thresholds.
- Automated 48-hour acceptance testing.
- Alertmanager notification integration.
- More detailed operational reporting.

## 22. License

MIT License.

See `LICENSE` for details.

---

**Glynac Log Management and Growth Monitoring**

Reusable automation for controlled log retention, growth monitoring and operational visibility.
