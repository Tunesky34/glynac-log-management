# Glynac Log Management and Growth Monitoring Runbook

**Document type:** Operational deployment and recovery runbook  
**Environment:** Ubuntu 24.04 lab and compatible Linux systems  
**Automation:** Ansible  
**Status:** Lab-tested; production deployment requires environment-specific review

---

## 1. Purpose

This runbook provides operational instructions for deploying, validating, maintaining, troubleshooting and rolling back the Glynac Log Management and Growth Monitoring solution.

The solution is designed to reduce the risk of server disk exhaustion caused by uncontrolled log growth.

It provides the following capabilities:

- Log rotation and retention using logrotate.
- Optional systemd journald storage limits.
- Optional Docker container log limits.
- Automated log growth monitoring.
- Prometheus metrics through the Node Exporter textfile collector.
- Prometheus alert rules.
- Ansible-based deployment and configuration management.
- Validation, troubleshooting and rollback procedures.

**Important environment limitation:** This project has been developed and tested in a laboratory environment. It has not been deployed to Glynac production infrastructure. All production deployments must be reviewed and approved by the responsible infrastructure team.

The current lab configuration monitors and rotates only:

`/var/log/myapp/flood-test.log`

It does not automatically manage every system or application log.

## 2. Prerequisites

### 2.1 Operating system and software

The tested environment uses Ubuntu 24.04.

Required components:

| Component | Requirement |
|---|---|
| Operating system | Ubuntu 24.04 or explicitly tested compatible distribution |
| Python | Python 3 on the target |
| Ansible | Ansible Core on the control machine |
| SSH | Working SSH access to remote targets |
| Privileges | Sudo or equivalent privilege escalation |
| Logrotate | Installed by the Ansible role |
| Node Exporter | Installed and configured with the textfile collector |
| Prometheus | Required for central metrics and alert evaluation |
| Disk space | Sufficient space for active logs and rotated files |
| Inventory | Valid Ansible inventory for the target hosts |

The Ansible role installs `logrotate` and `python3` on managed targets.

Node Exporter and Prometheus are not installed by this role. They must be provided separately.

### 2.2 Network access

The following ports may be required, depending on the deployment architecture.

| Port | Service | Purpose |
|---|---|---|
| 22/TCP | SSH | Remote Ansible administration |
| 9100/TCP | Node Exporter | Host and custom metrics scraping |
| 9090/TCP | Prometheus | Prometheus web interface and API |

Network requirements:

- The Ansible control machine must be able to reach target servers over SSH.
- Prometheus must be able to reach Node Exporter on managed hosts.
- Administrators must have authorized access to the Prometheus interface.
- DNS or IP connectivity must be configured appropriately.

Do not expose Node Exporter or Prometheus ports directly to the public internet. Restrict access using host firewalls, security groups, private networks or VPN access.

The monitoring script does not require inbound internet connectivity to monitor local files.

### 2.3 Pre-deployment checks

Before deployment:

1. Confirm that the target server is the intended host.
2. Confirm SSH connectivity.
3. Confirm sudo privileges.
4. Check available disk space.
5. Identify the application log directory and its owner.
6. Review existing logrotate policies.
7. Review existing journald configuration.
8. Review existing Docker daemon configuration.
9. Review existing Prometheus configuration.
10. Back up every existing configuration that may be changed.

Example checks:

```bash
df -h /

python3 --version

ansible --version

sudo logrotate --version

sudo journalctl --disk-usage

sudo systemctl status ssh --no-pager
```

Do not proceed if existing configuration ownership or behaviour is unclear.

## 3. Installation

### 3.1 Obtain the repository

After the project has been published to the approved GitHub repository:

```bash
git clone YOUR_GITHUB_REPOSITORY_URL

cd glynac-log-management
```

Replace `YOUR_GITHUB_REPOSITORY_URL` with the actual repository URL.

### 3.2 Configure the Ansible inventory

The supplied inventory is intended for the local laboratory environment.

For remote servers, copy the example inventory:

```bash
cp ansible/inventory/hosts.example.yml \
   ansible/inventory/hosts.yml
```

Edit the inventory:

```bash
nano ansible/inventory/hosts.yml
```

Example inventory:

```yaml
---
all:
  children:
    worker:
      hosts:
        worker01:
          ansible_host: YOUR_LAB_IP
          ansible_user: YOUR_SSH_USER
          ansible_ssh_private_key_file: ~/.ssh/id_ed25519
```

Replace the example values with the actual target hostname, IP address and SSH user.

Do not commit private SSH keys, passwords or other credentials to the repository.

### 3.3 Configure SSH authentication

Generate an SSH key if one is not already available:

```bash
ssh-keygen -t ed25519
```

Install the public key on the target:

```bash
ssh-copy-id YOUR_SSH_USER@YOUR_LAB_IP
```

Test connectivity:

```bash
ssh YOUR_SSH_USER@YOUR_LAB_IP
```

Test Ansible connectivity:

```bash
ANSIBLE_CONFIG=ansible/ansible.cfg \
ansible all -i ansible/inventory/hosts.yml \
-m ping
```

### 3.4 Configure privilege escalation

The deployment requires administrative privileges.

The supplied laboratory inventory uses:

```yaml
ansible_become: true
```

For remote hosts, use the appropriate privilege escalation configuration.

If sudo requires a password, execute Ansible with:

```bash
--ask-become-pass
```

Never store sudo passwords in plaintext inventory files.

## 4. Configuration

The Ansible role defaults are located at:

`ansible/roles/log_management/defaults/main.yml`

Modify these defaults or provide appropriate host/group variables according to the server's requirements.

### 4.1 Main feature switches

| Variable | Lab default | Purpose |
|---|---|---|
| `log_management_enabled` | true | Enables the role |
| `logrotate_enabled` | true | Enables log rotation |
| `journald_enabled` | false | Enables journald storage limits |
| `docker_logging_enabled` | false | Enables Docker logging configuration |
| `log_growth_monitor_enabled` | true | Enables growth monitoring |
| `prometheus_rules_enabled` | false | Enables Prometheus rule deployment |

Optional features must be reviewed before enabling them.

### 4.2 Important configuration variables

| Variable | Lab default | Purpose |
|---|---|---|
| `logrotate_frequency` | daily | Rotation frequency |
| `logrotate_retention` | 7 | Number of retained rotations |
| `logrotate_max_size` | 80M | Maximum size threshold triggering rotation |
| `logrotate_create_mode` | 0640 | Permissions for newly created log files |
| `logrotate_create_owner` | root | Owner of newly created logs |
| `logrotate_create_group` | adm | Group of newly created logs |
| `journald_system_max_use` | 500M | Journald storage cap |
| `journald_system_keep_free` | 1G | Space journald should keep free |
| `docker_log_max_size` | 50m | Maximum individual Docker log file size |
| `docker_log_max_file` | 5 | Number of retained Docker log files |
| `log_growth_threshold_bytes` | 1073741824 | Growth alert threshold in bytes |
| `log_growth_stale_seconds` | 180 | Maximum permitted monitoring metric age |
| `log_management_manage_log_directory` | false | Controls creation and management of the application log directory |

These values are laboratory defaults, not universal production recommendations.

Adjust them according to the server role, disk capacity, application logging behaviour, retention requirements and operational policies.

### 4.3 Monitored log files

The current configuration monitors:

```yaml
log_files:
  - /var/log/myapp/flood-test.log

include_rotated: true
```

To monitor another application log, update `log_files` after reviewing its ownership, permissions, rotation behaviour and application requirements.

The role does not create or modify `/var/log/myapp` by default because:

```yaml
log_management_manage_log_directory: false
```

The target log directory must therefore exist and have appropriate permissions.

### 4.4 Optional journald configuration

Journald automation is disabled by default.

To enable it after review:

```yaml
journald_enabled: true
journald_system_max_use: 500M
journald_system_keep_free: 1G
```

Review existing journald configuration and retention requirements before applying these limits.

### 4.5 Optional Docker configuration

Docker automation is disabled by default.

Example:

```yaml
docker_logging_enabled: true
docker_log_max_size: 50m
docker_log_max_file: "5"
```

**Important:** The current role refuses to overwrite an existing `/etc/docker/daemon.json`. If that file exists, a reviewed merge is required before Docker logging automation can proceed.

Changing the default logging driver does not automatically update existing containers. Containers may need to be recreated with the intended logging configuration.

### 4.6 Prometheus rules

Prometheus rule deployment is disabled by default.

Enable it only after confirming:

- Prometheus is installed.
- `promtool` is available on the deployment target.
- The intended rules directory exists or can safely be created.
- The Prometheus `rule_files` configuration includes the deployed rule file.
- The existing Prometheus configuration has been reviewed.

The role deploys the rule file but does not automatically configure every existing Prometheus installation.

## 5. Deployment

For the supplied localhost lab inventory, the complete setup command is:

```bash
./scripts/setup-lab.sh
```

Review-only setup is available with:

```bash
./scripts/setup-lab.sh --check --diff
```

### 5.1 Validate the playbook

Before deployment, run:

```bash
ANSIBLE_CONFIG=ansible/ansible.cfg \
ansible-playbook \
  -i ansible/inventory/hosts.yml \
  ansible/playbooks/site.yml \
  --syntax-check
```

### 5.2 Review proposed changes

Run Ansible in check mode:

```bash
ANSIBLE_CONFIG=ansible/ansible.cfg \
ansible-playbook \
  -i ansible/inventory/hosts.yml \
  ansible/playbooks/site.yml \
  --check --diff
```

Review the output carefully.

Check that the proposed changes do not overwrite existing configurations unexpectedly.

### 5.3 Back up existing configurations

Before applying the playbook, back up any existing files that may be affected.

Examples include:

- `/etc/logrotate.conf`
- Existing application logrotate policies.
- `/etc/systemd/journald.conf` and existing drop-ins.
- `/etc/docker/daemon.json`
- `/etc/prometheus/prometheus.yml`
- Existing Prometheus rule files.
- Existing systemd service and timer files with matching names.

Use a protected backup location and record which files existed before deployment.

### 5.4 Execute deployment

The deployment command is:

```bash
ANSIBLE_CONFIG=ansible/ansible.cfg \
ansible-playbook \
  -i ansible/inventory/hosts.yml \
  ansible/playbooks/site.yml
```

For remote hosts requiring a sudo password:

```bash
ANSIBLE_CONFIG=ansible/ansible.cfg \
ansible-playbook \
  -i ansible/inventory/hosts.yml \
  ansible/playbooks/site.yml \
  --ask-become-pass
```

### 5.5 What deployment does

Depending on the enabled feature switches, the Ansible role:

1. Installs required packages.
2. Deploys the logrotate configuration.
3. Installs the log rotation systemd service and timer.
4. Deploys the monitoring script.
5. Creates monitoring configuration and runtime directories.
6. Deploys the monitoring systemd service and timer.
7. Enables and starts the applicable timers.
8. Optionally deploys journald limits.
9. Optionally deploys Docker logging configuration.
10. Optionally deploys Prometheus alert rules.

The current lab configuration enables log rotation and growth monitoring.

Journald, Docker and Prometheus rule deployment remain disabled by default.

## 6. Verification

After deployment, verify each enabled component.

### 6.1 Check logrotate configuration

Validate the installed application policy:

```bash
sudo logrotate --debug \
  /etc/log-growth-monitor/logrotate.conf
```

Check the general system logrotate configuration:

```bash
sudo logrotate -d /etc/logrotate.conf
```

Inspect the configured policy:

```bash
sudo cat /etc/log-growth-monitor/logrotate.conf
```

For the current lab, the expected policy includes:

- Daily rotation.
- 80M size threshold.
- Seven retained rotations.
- Compression.
- Missing-file tolerance.
- Empty-file suppression.
- Creation permissions of 0640.

Debug mode does not perform rotation.

### 6.2 Check the rotation timer

```bash
systemctl status logrotate-myapp.timer --no-pager

systemctl list-timers logrotate-myapp.timer --no-pager
```

The lab timer checks the configured test log every 15 minutes.

Check the service:

```bash
sudo systemctl status logrotate-myapp.service --no-pager
```

A oneshot service may show `inactive (dead)` after successfully completing its task. Check its last execution result and journal rather than treating that state alone as a failure.

### 6.3 Check journald

If journald management is enabled:

```bash
sudo journalctl --disk-usage

sudo systemctl status systemd-journald --no-pager

sudo journalctl -u systemd-journald -n 50 --no-pager
```

Confirm that the configured drop-in exists:

```bash
sudo cat \
  /etc/systemd/journald.conf.d/60-log-management.conf
```

Journald limits do not mean that binary journal files should be managed using logrotate. Never apply ordinary logrotate policies to active journald binary files.

### 6.4 Check Docker

If Docker logging management is enabled:

Check the Docker service:

```bash
sudo systemctl status docker --no-pager
```

Check the default logging driver:

```bash
sudo docker info --format '{{.LoggingDriver}}'
```

Inspect a container:

```bash
sudo docker inspect \
  --format '{{.HostConfig.LogConfig}}' \
  CONTAINER_NAME
```

Replace `CONTAINER_NAME` with the actual container name.

The expected logging configuration should match the approved Docker daemon settings.

Remember that existing containers may retain their previous logging configuration until recreated.

### 6.5 Check the monitoring service

```bash
sudo systemctl status log-growth-monitor.timer --no-pager

sudo systemctl list-timers log-growth-monitor.timer --no-pager

sudo systemctl status log-growth-monitor.service --no-pager
```

Inspect monitoring output:

```bash
sudo tail -n 50 \
  /var/log/log-growth-monitor/monitor.log
```

Check the installed monitoring configuration:

```bash
sudo cat /etc/log-growth-monitor/monitor.json
```

Check the monitoring state:

```bash
sudo cat /var/lib/log-growth-monitor/state.json
```

### 6.6 Check Node Exporter

Confirm Node Exporter is running:

```bash
sudo systemctl status prometheus-node-exporter --no-pager
```

Check its metrics endpoint:

```bash
curl -s http://localhost:9100/metrics | head
```

Check the custom metrics:

```bash
curl -s http://localhost:9100/metrics |
  grep -E 'log_file_growth|log_growth_monitor'
```

The current project exports metrics including:

- `log_file_growth_bytes_total`
- `log_file_size_bytes`
- `log_growth_monitor_last_success_timestamp_seconds`

Confirm that the metric labels identify the intended server and monitored file.

### 6.7 Check Prometheus

Open the Prometheus interface from an authorized network:

```text
http://PROMETHEUS_SERVER:9090
```

Check the scrape targets and confirm Node Exporter is healthy.

Run a query:

```promql
log_file_growth_bytes_total
```

Check the growth over five minutes:

```promql
increase(log_file_growth_bytes_total[5m])
```

Check the Prometheus Alerts page.

Confirm that the expected rules are loaded:

- `LogGrowingTooFast`
- `LogGrowthMonitorStale`
- `LogGrowthMonitorMissing`
- `LogGrowthTestAlert`

The test alert is intended for laboratory validation. Review it before using the rules in production.

### 6.8 Check Ansible idempotency

Run the playbook a second time:

```bash
ANSIBLE_CONFIG=ansible/ansible.cfg \
ansible-playbook \
  -i ansible/inventory/hosts.yml \
  ansible/playbooks/site.yml
```

Review the results.

A successful idempotent run should not repeatedly change unchanged configuration files or unnecessarily restart services.

Investigate repeated changes before considering the deployment complete.

## 7. Troubleshooting

| Problem | Possible cause | Action |
|---|---|---|
| Logrotate does not rotate | Incorrect policy, size below threshold or timer issue | Run logrotate debug, inspect policy and timer |
| Docker logs keep growing | Existing container uses different logging options | Inspect daemon configuration


systemctl --failed
sudo systemctl status systemd-journald --no-pager
sudo systemctl status docker --no-pager
sudo systemctl status prometheus --no-pager

sudo systemctl stop log-growth-monitor.timer
sudo systemctl disable log-growth-monitor.timer
sudo systemctl stop logrotate-myapp.timer
sudo systemctl disable logrotate-myapp.timer
## 8. Rollback

Rollback must only be performed during an approved recovery. Do not execute these steps during normal operation.

### 8.1 Stop project timers

During an approved rollback, stop and disable the project timers:

- `log-growth-monitor.timer`
- `logrotate-myapp.timer`

### 8.2 Restore configuration

Restore previous versions of project-managed configuration files from verified backups:

- `/etc/log-growth-monitor/logrotate.conf`
- `/etc/log-growth-monitor/monitor.json`
- `/etc/systemd/system/log-growth-monitor.service`
- `/etc/systemd/system/log-growth-monitor.timer`
- `/etc/systemd/system/logrotate-myapp.service`
- `/etc/systemd/system/logrotate-myapp.timer`
- `/etc/systemd/journald.conf.d/60-log-management.conf`
- `/etc/docker/daemon.json`
- `/etc/prometheus/rules/log-growth.yml`

Only restore or remove files that belong to this project. Do not overwrite existing Docker or Prometheus configuration without reviewing it.

Reload systemd after changing unit files:

`sudo systemctl daemon-reload`

Restart affected services only when their configuration has changed and the recovery plan requires it.

### 8.3 Verify recovery

Check service health:

`systemctl --failed`

Check disk space:

`df -h`

Check application logs:

`sudo ls -lah /var/log/myapp/`

Confirm that monitoring, application logging and required services are functioning.

### 8.4 Protect data

Never indiscriminately delete:

- Active or rotated application logs.
- Docker volumes or container data.
- Nomad data under `/opt/nomad/data`.
- Database files or backups.
- Unrelated monitoring data.

Existing Docker containers may require controlled recreation for changed logging settings to take effect. Preserve their volumes.
