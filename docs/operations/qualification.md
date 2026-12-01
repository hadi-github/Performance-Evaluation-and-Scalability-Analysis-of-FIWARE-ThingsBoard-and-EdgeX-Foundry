# Run a qualification

A qualification checks that a particular workload can be generated and observed on the selected platform. It has its own run ID and evidence directory. Only experimental repetitions contribute to the platform comparison.

| Workload | What the qualification checks |
|---|---|
| W1 | The generator and sink sustain the higher dispatch rate for the full workload window. |
| W2 | All active replicas recognize the enlarged device cohort. |
| W3 | The larger payload reaches the sink and survives history read-back. |
| W4 | One replica per replicated service uses the same two-core application pool as the baseline. |

### Select and check a plan

On the controller, complete [SSH setup](ordinary-campaign.md#configure-ssh-access) and prepare the hosts using the [deployment guide](fresh-host-deployment.md). From the repository root, list qualification IDs, platforms and recorded status:

```sh
python3 scripts/qualification.py list
```

In the private root `.env`, set `IOTBENCH_QUAL_RUN_ID` to the selected ID. The runner obtains the platform, devices, rate and duration from the indexed plan. A consumed or superseded ID cannot be launched again.

```sh
python3 scripts/qualification.py check
```

This checks the qualification index and plan. An empty `problems` list means those checks passed. The launcher validates the receipt when you run `launch`. Before launch, confirm that the W runner’s dedicated remote results directory is available on the hosts. It is defined by `W_REMOTE_RESULTS` in `scripts/run-workload-campaign.py`; the baseline results-path setting applies to B0.

### Launch and monitor

Before launch, obtain a fresh authorization covering the selected unused run ID and the current checkout. The receipts shipped in this revision do not authorize any of the three unused W4 IDs. Set `IOTBENCH_QUAL_RECEIPT` in the root `.env` to the matching receipt filename without `.json`. Then run on the controller:

```sh
python3 scripts/qualification.py launch
```

This starts the reviewed W launcher, which verifies the receipt and plan, activates the platform, runs its readiness checks, and captures the workload. In another controller terminal:

```sh
python3 scripts/qualification.py watch
```

The watch command follows generator progress over SSH. The log appears after capture begins. Ctrl-C stops the viewer. For infrastructure metrics, prepare monitoring on the two hosts from their repository roots:

- **SUT:** with the platform up, install the host exporters once using `sudo env ALLOW_FROM="$LOAD_HOST_IP" make exporters-install` (set `LOAD_HOST_IP` to the generator’s address first). Start the matching profile with `make exporters-up P=fiware`, substituting `thingsboard` or `edgex` as needed.
- **Load host:** set the SUT and load addresses in the root `.env`. Copy `monitoring/.env.example` to `monitoring/.env` on first setup and set `GF_ADMIN_PASSWORD`. Run `scripts/monitoring.sh up`, then `scripts/monitoring.sh check`. The target table shows scrape health for the active platform.

See the [monitoring guide](../../monitoring/README.md) for dashboards and exporter ports.

The launcher prints its exit code and evidence directory under `results/workload-batch-20261108/evidence/<run-id>/`. Inspect the run result, capture health and the workload-specific check before interpreting a pass. For baseline endpoint qualification, the separate [B0 qualification script](../../results/feasible-campaign/qualify-endpoint.py) records the original testbed procedure and contains host-specific settings.
