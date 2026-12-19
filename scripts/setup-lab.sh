#!/usr/bin/env bash
set -Eeuo pipefail

PROJECT_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"

ANSIBLE_CONFIG=ansible/ansible.cfg \
  ansible-playbook \
  -i ansible/inventory/hosts.yml \
  ansible/playbooks/site.yml \
  "$@"
