# Lab Evidence

This page records the evidence supplied with the lab implementation. The screenshots are supporting evidence, not a substitute for the required 48-hour acceptance soak.

## Week 2: rotation and caps

| Check | Evidence | Result |
|---|---|---|
| Journald inventory and usage | [journal inventory](./Screenshot%20from%202026-12-18%2016-31-57.png), [journal usage](./Screenshot%20from%202026-12-18%2016-08-57.png) | Journald files were identified; the captured baseline reported 1.5G. |
| Logrotate dry-run | [logrotate debug](./Screenshot%20from%202026-12-18%2017-02-58.png) | The policy was parsed successfully. |
| Logrotate execution | [rotation result](./Screenshot%20from%202026-12-18%2017-13-11.png), [rotation details](./Screenshot%20from%202026-12-18%2017-14-10.png) | The application log rotated and a new active file was created. |
| Docker json-file limits | [Docker inspection](./Screenshot%20from%202026-12-18%2017-32-32.png), [container logs](./Screenshot%20from%202026-12-18%2017-39-09.png) | A disposable container was inspected with `max-size=10m` and `max-file=3`. |
| pgBackRest policy | [pgBackRest check](./Screenshot%20from%202026-12-18%2017-42-31.png) | A separate pgBackRest policy was tested in the lab. |

These checks demonstrate Week 2 activity. They do not prove that every production log source is covered by this role; PostgreSQL, pgBackRest, Nomad and Docker paths still require host-specific configuration.

## Week 3: growth alert

The monitoring pipeline produced `1101074472` cumulative bytes for the test log in [monitor metrics](./Screenshot%20from%202026-12-18%2023-05-12.png). Prometheus loaded the production rule in [Prometheus rules](./Screenshot%20from%202026-12-18%2021-18-11.png), and the deliberate short-window flood caused `LogGrowthTestAlert` to fire in [firing alert](./Screenshot%20from%202026-12-18%2021-37-03.png).

The production `LogGrowingTooFast` rule was loaded but inactive in that evidence. The evidence therefore proves the lab alert path, not a sustained `>1 GiB/24h` production-alert firing event.

## Week 4: Ansible packaging

The first deployment completed with `ok=16 changed=9` in [initial deployment](./Screenshot%20from%202026-12-18%2022-43-08.png). A subsequent check-mode run completed with `ok=13 changed=0` in [idempotency check](./Screenshot%20from%202026-12-18%2022-50-34.png).

The reproducible lab setup command is:

```bash
./scripts/setup-lab.sh
```

Use `./scripts/setup-lab.sh --check --diff` for a review-only run. The role also rotates its own monitor log and expands rotation across every configured `log_files` entry.

## Remaining acceptance evidence

The repository still needs a recorded 48-hour soak with start/end disk measurements, maximum active and rotated log sizes, alert observations, and recovery results.
