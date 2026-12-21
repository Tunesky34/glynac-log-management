# Glynac Log Management and Growth Monitoring

A reusable Ansible-based log management and growth-monitoring solution for Linux infrastructure.

The project provides controlled application log rotation, cumulative log-growth monitoring, Prometheus metrics, alert rules, systemd scheduling and reusable Ansible automation.

**Project status:** Lab implementation deployed and validated. Extended 48-hour acceptance testing remains a separate operational validation activity.

---

## 1. Problem Statement

Unmanaged log files can consume server storage, affect application availability and make incident investigation difficult.

Previous operational incidents included:

- A backup log growing to approximately 9 GB.
- System logs growing by 1.6–4 GB per day during an incident.
- Unclear ownership of log rotation and monitoring.
- Limited visibility into which logs were growing excessively.

These problems demonstrate the need for controlled retention, monitoring, alerting and clear operational ownership.

This project provides a reusable solution for managing configured log files and detecting abnormal growth.

## 2. Project Objectives

The project aims to:

- Configure controlled log rotation.
- Retain a defined number of rotated log files.
- Monitor cumulative log growth and current file size.
- Track uncompressed rotated copies of configured logs.
- Export custom metrics through the Prometheus Node Exporter textfile collector.
- Detect excessive log growth.
- Detect stale or missing monitoring metrics.
- Automate installation and configuration using Ansible.
- Schedule monitoring and rotation through systemd timers.
- Provide reusable server profiles for gateways, workers and database servers.
- Support controlled failure and recovery demonstrations.
- Keep potentially disruptive system-wide configuration changes disabled by default.

## 3. Scope and Safety

### 3.1 Current implementation scope

The current lab implementation monitors and rotates:

`/var/log/myapp/flood-test.log`

Uncompressed rotated copies of this same log are included in growth tracking.

Compressed rotated files are ignored.

The project does not automatically monitor every file under `/var/log`.

### 3.2 Optional integrations

The following configuration features are available but disabled by default:

| Feature | Default | Purpose |
|---|---|---|
| Application log rotation | Enabled | Rotates the configured test log |
| Growth monitoring | Enabled | Tracks file growth and exports metrics |
| Journald configuration | Disabled | Applies reviewed journald storage limits |
| Docker logging configuration | Disabled | Configures Docker log rotation |
| Prometheus rules deployment | Disabled | Deploys project alert rules |

Docker automation deliberately refuses to overwrite an existing `/etc/docker/daemon.json` without a reviewed merge strategy.

The role does not create or modify `/var/log/myapp` by default.

### 3.3 Important limitations

PostgreSQL, pgBackRest, Nomad and other application log sources are deployment considerations, not currently implemented automatic integrations.

Their paths, retention policies and ownership must be reviewed before adding them to the monitoring configuration.

Do not apply the lab configuration blindly to production systems.

## 4. Architecture

```text
              Linux Server
                   |
          Application / Test Log
                   |
                   v
       /var/log/myapp/flood-test.log
                   |
          +--------+--------+
          |                 |
          v                 v
       Logrotate       Growth Monitor
          |                 |
          v                 v
     Rotated Logs       State File
                            |
                            v
                    Prometheus Metrics
                            |
                            v
                  Node Exporter Textfile
                            |
                            v
                       Prometheus
                            |
                            v
                       Alert Rules
                            |
                            v
                    Alertmanager (optional)


                    Ansible Controller
                            |
                            v
                  Reusable Ansible Role
                            |
             +--------------+--------------+
             |              |              |
             v              v              v
          Gateway         Worker         Database
```

### Component responsibilities

**Logrotate**

- Applies the configured rotation policy.
- Uses daily rotation with an 80 MB maximum-size trigger.
- Runs through a systemd timer every 15 minutes.
- Retains seven rotated copies by default.
- Compresses rotated logs.
- The 80 MB threshold is not a strict hard cap; actual file size can temporarily exceed it between rotation checks.

**Growth monitoring script**

- Checks configured log files.
- Tracks cumulative growth.
- Tracks current file size.
- Maintains monitoring state.
- Writes Prometheus-compatible metrics.

**systemd**

Schedules the monitoring and rotation services.

Default schedules:

- Monitoring: every minute.
- Log rotation: every 15 minutes.

**Node Exporter**

Exposes the custom metrics through its textfile collector.

**Prometheus**

Scrapes the metrics and evaluates alert rules.

**Ansible**

Deploys the monitoring script, configuration files, systemd units and optional logging configuration.

## 5. Technologies Used

| Technology | Purpose |
|---|---|
| Ubuntu Linux | Lab and deployment operating system |
| Python 3 | Log-growth monitoring |
| Ansible | Configuration management and automation |
| logrotate | Log rotation and retention |
| systemd | Scheduled services and timers |
| Prometheus | Metrics collection and alert evaluation |
| Node Exporter | Textfile metric exposure |
| Alertmanager | Optional notification routing |
| Bash | Controlled log-generation testing |

## 6. Supported Log Sources

The project distinguishes between currently implemented functionality and potential integration targets.

| Log source | Current status | Integration consideration |
|---|---|---|
| Application logs | Implemented for the test log | Configure actual application paths and ownership |
| Syslog | Not automatically monitored | Review journald or syslog file locations |
| systemd journal | Optional configuration available | Review storage limits and journal retention |
| Docker container logs | Optional daemon configuration available | Review logging driver and per-container limits |
| PostgreSQL logs | Not integrated | Configure database-specific paths and retention |
| pgBackRest logs | Not integrated | Protect backup operations and diagnostic history |
| Nomad task logs | Not integrated | Review allocation and journald logging |
| Reverse proxy logs | Not integrated | Review access and error log volume |

Do not interpret a listed integration consideration as an automatically monitored log source.

## 7. Repository Structure

```text
.
├── .gitignore
├── LICENSE
├── README.md
│
├── docs/
│   ├── lab-evidence.md
│   └── runbook.md
│
├── logrotate/
│   └── myapp
│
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
│
├── scripts/
│   ├── generate-log-flood.sh
│   └── monitor-log-growth.py
│
├── tests/
│   ├── log-growth.test.yml
│   └── test_monitor_log_growth.py
│
└── ansible/
    ├── ansible.cfg
    ├── inventory/
    │   ├── hosts.yml
    │   ├── hosts.example.yml
    │   └── group_vars/
    │       ├── gateway.yml
    │       ├── worker.yml
    │       └── database.yml
    │
    ├── playbooks/
    │   └── site.yml
    │
    └── roles/
        └── log_management/
            ├── defaults/
            ├── handlers/
            ├── meta/
            ├── tasks/
            └── templates/
```

### Directory explanation

- `ansible/`: Inventory, playbook, role defaults, tasks and templates.
- `docs/`: Operational documentation and deployment runbook.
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
- Access to the target Linux servers.

### Managed servers

- Ubuntu 24.04 or a compatible systemd-based Linux distribution.
- Python 3.
- logrotate.
- Sufficient disk capacity for active logs and retained rotations.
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

Restrict access to monitoring and administration ports to trusted management networks.

## 9. Installation

Clone or copy the repository:

```bash
git clone https://github.com/Tunesky34/glynac-log-management.git
cd glynac-log-management
```

Install Ansible on the controller if required.

Review the role defaults:

```bash
cat ansible/roles/log_management/defaults/main.yml
```

Review the localhost inventory:

```bash
cat ansible/inventory/hosts.yml
```

The supplied inventory is configured for the localhost lab.

For remote deployments, use `hosts.example.yml` as a starting point and replace the example addresses with actual server details.

Configure SSH authentication and privilege escalation before deploying.

## 10. Quick Start

First validate the Ansible playbook:

```bash
ANSIBLE_CONFIG=ansible/ansible.cfg \
ansible-playbook \
  -i ansible/inventory/hosts.yml \
  ansible/playbooks/site.yml \
  --syntax-check
```

Review the proposed changes:

```bash
ANSIBLE_CONFIG=ansible/ansible.cfg \
ansible-playbook \
  -i ansible/inventory/hosts.yml \
  ansible/playbooks/site.yml \
  --check --diff
```

Deploy:

```bash
ANSIBLE_CONFIG=ansible/ansible.cfg \
ansible-playbook \
  -i ansible/inventory/hosts.yml \
  ansible/playbooks/site.yml
```

For remote hosts, specify the appropriate inventory.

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

| Variable | Lab default | Purpose |
|---|---:|---|
| `logrotate_frequency` | daily | Rotation frequency |
| `logrotate_retention` | 7 | Number of retained rotations |
| `logrotate_max_size` | 80M | Maximum-size rotation threshold |
| `journald_system_max_use` | 500M | Journald storage limit |
| `docker_log_max_size` | 50m | Docker log-file size limit |
| `docker_log_max_file` | 5 | Number of Docker log files |
| `log_growth_threshold_bytes` | 1073741824 | Growth alert threshold |
| `log_growth_stale_seconds` | 180 | Stale-monitor threshold |

The journald and Docker settings are reference defaults for optional integrations. They are not automatically applied while their switches are disabled.

### 11.3 Monitored files

The current lab configuration monitors:

```yaml
log_files:
  - /var/log/myapp/flood-test.log

include_rotated: true
```

To monitor another application log, review its ownership, permissions, path, expected volume and retention requirements before adding it.

### 11.4 Runtime configuration

The role deploys its configuration and runtime files outside the repository.

See Section 14 for the runtime paths.

## 12. Server Profiles

The repository includes three example server profiles:

- Gateway.
- Worker.
- Database.

They are defined under:

`ansible/inventory/group_vars/`

The profiles provide starting points for server-specific configuration. They do not automatically discover or monitor every service log on those machines.

### 12.1 Gateway profile

A gateway may host:

- Reverse proxies.
- API gateways.
- Authentication services.
- Web applications.
- Request routing components.

An engineer deploying to a gateway should review the following.

**Gateway application logs**

Identify application access, error and diagnostic logs. Confirm their owners and whether they are written to files or journald.

**Reverse proxy logs**

Review access and error logs separately. High request volumes can create significant log growth, especially during traffic spikes or incidents.

**Authentication logs**

Authentication and security events may have different retention requirements. Ensure security investigations are not affected by aggressive deletion.

**Request volume**

Estimate normal and peak request rates. Use these estimates to determine suitable rotation thresholds and storage requirements.

**Disk capacity**

Review available storage, operating-system requirements and the space needed for active logs plus rotated copies.

**Rotation and retention**

Adjust rotation size, frequency and retention to match traffic volume, operational requirements and security policy.

The gateway profile currently provides these defaults:

- Journald storage limit: 500 MB.
- Docker log size: 50 MB.
- Docker log files: 5.
- Log rotation retention: 14 days.

The Docker and journald values only take effect when their corresponding optional features are enabled.

### 12.2 Worker profile

Worker servers may host:

- Docker containers.
- Nomad tasks.
- Background processing services.
- Queue consumers.
- Scheduled jobs.
- Data-processing workloads.

An engineer deploying to a worker should review the following.

**Docker container logging**

Identify the logging driver and determine whether container logs are written to JSON files, journald or another destination.

The project provides optional Docker daemon logging configuration. Existing daemon configuration must be reviewed and safely merged.

**Nomad task logging**

Determine how Nomad tasks produce and retain logs. Nomad task output may be available through allocation logs and the system journal.

Do not assume the project currently monitors Nomad allocation logs automatically.

**Background worker logs**

Identify the output of queue consumers, scheduled jobs and background services.

High-volume workers can generate large logs even when the primary application is healthy.

**High-volume application output**

Estimate normal and peak output per workload. Consider repeated errors, retry loops and excessive debug logging.

**Container count**

Estimate the maximum number of active containers and their expected log volume.

**Per-container storage budgets**

Determine an acceptable storage budget for each container or workload. Review container logging limits and host-level disk capacity together.

The worker profile currently provides these defaults:

- Journald storage limit: 500 MB.
- Docker log size: 25 MB.
- Docker log files: 5.
- Log rotation retention: 14 days.

These are starting values, not universal production limits.

### 12.3 Database profile

Database servers require additional care because logs support troubleshooting, auditing, backup verification and recovery.

An engineer deploying to a database server should review the following.

**PostgreSQL log paths**

Identify the PostgreSQL logging configuration, including:

- `log_directory`.
- `log_filename`.
- `logging_collector`.
- `log_rotation_age`.
- `log_rotation_size`.

Do not assume PostgreSQL logs are stored under `/var/log/postgresql` on every installation.

**pgBackRest logs**

Identify where pgBackRest writes operational logs and how backup execution is recorded.

Review backup completion, failure messages and retention requirements.

**Backup operations**

Backup logs may be essential when investigating failed or incomplete backups.

Ensure log management does not remove evidence needed to verify backup and restore operations.

**Database diagnostics**

Database logs may be required for investigating slow queries, connection problems, replication failures and recovery incidents.

Coordinate retention with database administrators and operational requirements.

**Longer retention**

The database profile provides a longer starting retention period of 30 rotations.

The actual retention period should follow database, compliance and incident-response requirements.

**Protecting backup data**

Never apply generic cleanup rules to database backup directories.

Do not rotate, delete or modify database backup data using this project's application-log policy.

The database profile currently provides:

- Journald storage limit: 1 GB.
- Docker log size: 50 MB.
- Docker log files: 5.
- Log rotation retention: 30 days.

Journald and Docker remain disabled by default.

### 12.4 Profile selection

The inventory groups are:

```text
gateway
worker
database
```

Review the corresponding group variables before deployment.

For example:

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
| `log_file_growth_bytes_total` | Cumulative growth detected for the monitored log |
| `log_file_size_bytes` | Current monitored file size |
| `log_growth_monitor_last_success_timestamp_seconds` | Timestamp of the last successful monitoring run |

Metrics are written to:

`/var/lib/prometheus/node-exporter/log_growth.prom`

The Node Exporter textfile collector must be configured to read the matching directory.

### 13.2 Prometheus rules

The project includes four rules.

| Alert | Purpose |
|---|---|
| `LogGrowingTooFast` | Detects excessive log growth over 24 hours |
| `LogGrowthMonitorStale` | Detects monitoring that has stopped updating |
| `LogGrowthMonitorMissing` | Detects missing monitoring success metrics |
| `LogGrowthTestAlert` | Provides a laboratory alert test |

The production growth threshold is greater than 1 GiB over 24 hours.

The stale-monitor threshold is three minutes.

The test alert is configured with a 20 MiB growth threshold over five minutes.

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

### 15.0 Lab evidence from the supplied screenshots

The Week 2, Week 3 and Week 4 screenshot evidence is summarized in [docs/lab-evidence.md](docs/lab-evidence.md). It records successful rotation checks, the deliberate short-window alert firing, and an idempotent Ansible check-mode run. It does not claim that the 48-hour soak has passed.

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
logrotate --debug logrotate/myapp
```

The project has passed the six Python unit tests, Ansible syntax validation and Prometheus rule validation in the lab environment.

## 16. Controlled Log Flood and 48-Hour Acceptance Test

The repository includes:

`scripts/generate-log-flood.sh`

The script generates controlled test log output and includes duration and data-size limits.

### 16.1 Safety requirements

Run the test only on a disposable or approved laboratory server.

Before starting:

- Confirm the target is the test log, not a production application log.
- Check available disk space.
- Review the generator's duration, interval and size limits.
- Confirm log rotation is enabled.
- Confirm monitoring is active.
- Confirm the metrics file is being updated.
- Ensure the test cannot exhaust the host's disk.

The script's maximum permitted duration is 48 hours and its maximum permitted data limit is 2,048 MiB. The higher limit allows a deliberate test to exceed the production alert threshold of 1 GiB.

Do not remove these safeguards to increase test volume.

### 16.2 Acceptance procedure

The 48-hour acceptance test should be conducted as a monitored soak test.

1. Deploy the project to an isolated lab host.
2. Record the initial active log size and available disk space.
3. Record the monitoring metric baseline.
4. Start controlled log generation using reviewed generator settings.
5. Keep the monitoring and rotation timers active.
6. Check that metrics continue to update.
7. Inspect rotation and retention behaviour.
8. Review Prometheus alerts during the test.
9. Record any service failures, missing metrics or unexpected disk growth.
10. Stop the generator at the planned end of the test.
11. Verify that the monitoring service remains healthy.
12. Record final disk usage, log sizes, rotation files and alert status.

The 48-hour duration describes the acceptance observation period. It does not require generating logs continuously at maximum volume.

### 16.3 Acceptance criteria

| Area | Expected result |
|---|---|
| Monitoring | Successful metric updates throughout the test |
| Rotation | Configured rotation policy remains functional |
| Retention | Retained copies remain within configured limits |
| Disk usage | No uncontrolled disk exhaustion |
| Metrics | Prometheus receives valid custom metrics |
| Alerting | Relevant alert rules evaluate correctly |
| Service health | Monitoring and required services remain operational |
| Recovery | Normal operation continues after the generator stops |

### 16.4 Test evidence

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

**Status:** The current lab validation confirms the monitoring, rotation configuration, metrics and alerting pipeline. A complete 48-hour acceptance test has not yet been established by the existing test evidence.

## 17. Break/Fix Demonstration

The project supports controlled failure and recovery demonstrations.

### Demonstration 1: Log rotation configuration

In an isolated lab:

1. Temporarily disable the project's logrotate configuration.
2. Confirm the monitoring script continues to collect metrics.
3. Restore the rotation configuration.
4. Validate the configuration with logrotate.
5. Use an isolated test file to demonstrate actual rotation and recovery.

The previous lab demonstration successfully rotated an isolated recovery test file. It did not establish that the original 80 MB production-style threshold was triggered again.

### Demonstration 2: Docker logging configuration

This is an optional demonstration.

Use a disposable container and review the existing Docker daemon configuration before making changes.

The current role deliberately refuses to overwrite an existing `daemon.json`.

Docker logging settings may require controlled container recreation to take effect.

Preserve container volumes and application data.

### Demonstration 3: Prometheus alert

The lab demonstration temporarily lowered the test alert threshold to 1 KiB.

New log growth caused `LogGrowthTestAlert` to enter the firing state.

The original 20 MiB test threshold was subsequently restored and validated.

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
sudo logrotate --debug /etc/log-growth-monitor/logrotate.conf
```

### Ansible syntax

```bash
ANSIBLE_CONFIG=ansible/ansible.cfg \
ansible-playbook \
  -i ansible/inventory/hosts.yml \
  ansible/playbooks/site.yml \
  --syntax-check
```

### Prometheus targets

Check the Prometheus Targets page and confirm Node Exporter is reachable.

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
- Do not overwrite existing Docker daemon configuration without a reviewed merge.
- Do not apply journald limits without reviewing host requirements.
- Compressed rotated files are excluded from late-write tracking. If a rotated file is compressed or removed between monitoring runs, subsequent writes to that file cannot be counted.
- Review optional integrations before enabling them in production.

## 20. Operational Runbook

The detailed operational runbook is available here:

[docs/runbook.md](docs/runbook.md)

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

- The lab currently monitors only `/var/log/myapp/flood-test.log`.
- PostgreSQL and pgBackRest log discovery and monitoring are not implemented.
- Nomad allocation log monitoring is not implemented.
- Docker configuration is optional and disabled by default.
- Journald configuration is optional and disabled by default.
- Prometheus rule deployment is optional and disabled by default.
- Compressed rotated files are not included in late-write tracking.
- Alertmanager notification receivers require separate configuration.
- The 48-hour acceptance test requires a separate documented execution and evidence record.

Potential future improvements:

- Configurable application log discovery.
- PostgreSQL and pgBackRest integration.
- Nomad allocation log monitoring.
- Per-container Docker log monitoring.
- Per-server growth thresholds.
- Automated 48-hour acceptance testing.
- Alertmanager notification integration.
- More detailed operational reporting.

## 22. License

MIT License.

See [LICENSE](LICENSE) for details.

---

**Glynac Log Management and Growth Monitoring**

Reusable automation for controlled log retention, growth monitoring and operational visibility.
