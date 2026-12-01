# Run the benchmark

We compare FIWARE, ThingsBoard and EdgeX at 25 messages per second across 1,000 devices. The load host sends the requests and runs the sink. The system under test runs one platform at a time.

## Benchmark settings

| Setting | Value |
|---|---|
| Platforms | ThingsBoard, FIWARE with QuantumLeap and TimescaleDB, EdgeX |
| Workload | Constant open-loop rate, payload selector 0 |
| Replicas | Two per replicated tier, sharing CPU cores 4–5 |
| Run duration | 5 minutes of warm-up followed by 10 minutes of measurement |
| Sink observation | 900-second drain ceiling relative to the measurement window, 30-second quiet interval at cutoff, then 30 seconds to observe late receipts |
| Load host | Generator on cores 0–1, sink on core 2, monitoring on core 3, `GOGC=400` |
| Repetitions | Five planned per platform, interleaved in the run matrix |
| Primary latency | Time from application dispatch to the first complete message received by the sink, measured on the load host |

The [measurement guide](../methodology/README.md) explains how we match messages across requests, sink receipts and stored history.

## Configure SSH access

On the machine that will launch the benchmark, open the repository root. For first-time setup, copy the template:

```sh
cp .env.example .env
```

Edit the root `.env` for your deployment:

- Replace `IOTBENCH_SUT_IP` with the platform server’s address and `IOTBENCH_LOAD_IP` with the generator’s address. The template uses documentation-only IPs. The generator must reach the SUT, and the platform must reach the sink on the generator.
- Keep the SSH aliases `bench-sut` and `bench-load`, or choose your own. Set `IOTBENCH_SSH_USER` and each server’s SSH port. Set `IOTBENCH_SSH_KEY` to your private key **path**, or leave it empty to use your usual SSH keys. The login must already work without a password prompt. Set `IOTBENCH_JUMP` only if the load host needs a jump host.
- Set the SUT paths to your platform checkout and Compose files. On the load host, choose writable paths for `IOTBENCH_LOAD_ROOT` and `IOTBENCH_REMOTE_RESULTS`.

Validate the values, then generate the SSH config:

```sh
scripts/configure-from-env.sh --check
scripts/configure-from-env.sh
```

For first-time host-key setup, the script also supports `--trust`. Verify the host key fingerprints against a trusted source before using the connections. With the template aliases and config path, test both logins from the same checkout:

```sh
ssh -F .iotbench-ssh-config -o BatchMode=yes -o StrictHostKeyChecking=yes bench-sut hostname
ssh -F .iotbench-ssh-config -o BatchMode=yes -o StrictHostKeyChecking=yes bench-load hostname
```

Each command should print the expected server’s hostname. Use your configured aliases and file path if you changed them.

## Prepare the campaign SUT

Follow the [deployment guide](fresh-host-deployment.md) for host and generator setup. Prepare the selected platform on the SUT before using the launcher. Run these commands from the repository root.

- **ThingsBoard:** On a fresh SUT, run `COMPOSE_PROJECT_NAME=tbq20261105 make -C deploy/thingsboard install`, then `COMPOSE_PROJECT_NAME=tbq20261105 make -C deploy/thingsboard up N=2`. Both commands must use the launcher’s project name so they share the initialized database volume. If the standalone `tb` stack is running, stop it before starting the campaign stack because they publish the same ports.
- **EdgeX:** Build with `COMPOSE_PROFILES=export make -C deploy/edgex build` so the build includes the HTTP exporter. Campaign activation uses the local images with `--no-build --pull never`.
- **FIWARE:** Set `IOTBENCH_FW_DIR` to the SUT’s absolute `deploy/fiware` directory. Alongside the baseline images, pull the two history images with `docker compose -f deploy/fiware/fiware-history-candidate/compose.yaml pull timescale quantumleap`.

**CPU accounting prerequisite.** On the SUT, the collector reads each container’s
`usage_usec` counter from `/sys/fs/cgroup/system.slice/docker-<full-container-id>.scope/cpu.stat`.
This requires cgroup v2 and the systemd-style path shown here. A cgroup v2 host
using Docker’s `cgroupfs` driver can list containers in `/inventory` while
returning `NA` for their CPU usage. Before starting a measured run, confirm that
`/snapshot` shows a numeric value in column four for every platform container
you intend to measure.

Start the CPU capture helper in a separate SUT terminal and leave it running during the measurement. Use an account with Docker access. Enter the load host’s source IP as seen by the SUT.

```bash
read -rp 'Load host IP: ' load_ip
taskset -c 0 python3 scripts/cpu-capture-server.py --allow "${load_ip:?enter the load host IP}" \
  --project tbq20261105 --project fiware --project fiwhc --project edgex
```

With the selected platform running, check `curl -fsS http://127.0.0.1:18085/inventory` on the SUT. It should list that project’s containers. From the load host, run `curl -fsS "http://${SUT_HOST:?set SUT_HOST}:18085/snapshot"`. The fourth column should contain numeric CPU usage in microseconds. The collector reads cgroup v2 counters under `/sys/fs/cgroup/system.slice/docker-<id>.scope/cpu.stat`. An `NA` value means the counter could not be read.

## Run one repetition

1. Open the [run matrix](../../results/feasible-campaign/run-matrix.json). Each entry gives the platform, run ID, seed and plan for one repetition. Use the platform and run ID from the same entry.
2. From the repository root, set `PLATFORM` and `RUN_ID` to those values. Set `REVIEW_RECEIPT` to the review receipt ID for this execution. A fresh clone does not supply one. The launcher requires that argument to start a workload.

```sh
campaign=results/feasible-campaign
python3 "$campaign/run-feasible-campaign.py" launch \
  --platform "${PLATFORM:?set PLATFORM}" \
  --run-id "${RUN_ID:?set RUN_ID}" \
  --plan "$campaign/plans/$RUN_ID.json" \
  --execute-reviewed --sol-review "${REVIEW_RECEIPT:?set REVIEW_RECEIPT}"
```

The launcher starts the selected stack, checks its resources and readiness, runs the workload, and collects the results. On normal completion it stops the services and keeps their data volumes.

## Check the results

Open `results/feasible-campaign/evidence/<run-id>/run-result.json` to check the run outcome. Use the per-run analysis to see how many messages were acknowledged, received by the sink and found in stored history. Keep failed attempts in the results and report how many repetitions produced valid measurements.

After collecting runs, set `RUNS_DIR` to the directory containing their `*.dispatch-analysis.json` files. The script searches subdirectories. A fresh clone has the plans only. From the repository root:

```sh
RUNS_DIR=results/feasible-campaign/evidence   # change if your files are elsewhere
python3 scripts/aggregate-runs.py "$RUNS_DIR" --out baseline-summary
```

This writes `runs.csv` and `summary.md`. Report p99 latency for each repetition. Pooling messages from different runs gives a different statistic.
