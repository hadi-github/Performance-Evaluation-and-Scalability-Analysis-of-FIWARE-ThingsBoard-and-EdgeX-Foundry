# Workloads

The load generator sends telemetry to ThingsBoard, FIWARE or EdgeX at a fixed total rate. Each platform receives the same schedule through its own HTTP API.

## Which plan should I use?

| Task | Start here |
|---|---|
| Learn the plan format | [Fixture smoke plan](plans/fixture-smoke.json). It targets a local test endpoint and takes 25 seconds across three steps. |
| Try one platform | Choose its smoke plan in [plans/](plans/). Before sending traffic, copy the plan and set its target URLs for your deployment. |
| Inspect a benchmark repetition | Use the [baseline runbook](../docs/operations/ordinary-campaign.md) for B0 or the [W1–W4 matrix](campaigns/fixed-points-w1-w4/run-matrix.json) for the variants. Each matrix entry pairs a platform and repetition with a specific plan and deployment. |

## Read a plan

Open the [first FIWARE W1 plan](campaigns/fixed-points-w1-w4/plans/w1dp-fw-r01-20261108.json). Its `adapter` selects FIWARE, `devices` sets the population to 1,000, and `schedule.steps` sends 50 messages per second across that population for five minutes of warm-up and ten minutes of measurement. Replica counts and CPU allocation belong to the matrix entry.

B0 uses 25 messages/s, 1,000 devices and two replicas per replicated service. Each variant changes one setting. W1 doubles the rate, W2 doubles the device count, W3 adds 1,024 bytes of application data per message, and W4 uses one replica while keeping the two-core CPU budget. See the [methodology](../docs/methodology/README.md#workloads) for how these choices affect the comparison.

From the repository root, preview a schedule without starting Docker or sending requests:

```sh
go build -o bin/benchctl ./cmd/benchctl
bin/benchctl resolve -plan workloads/plans/fixture-smoke.json
```

The public campaign plans use example addresses. Their IDs and workload settings match the original plans, but their file hashes have changed. The offline resolution snapshot also uses the example addresses. Use a fresh authorization for these copies. Keep the checked-in campaign plans intact. The matrix refers to them by ID and file hash. For a new workload, start from an [example plan](plans/). For an existing W1–W4 repetition, inspect the plan with its matrix run ID:

```sh
run_id=w1dp-fw-r01-20261108
bin/benchctl resolve -run-id "$run_id" \
  -plan "workloads/campaigns/fixed-points-w1-w4/plans/$run_id.json"
```

The campaign generator is [k6/gen.js](k6/gen.js).
