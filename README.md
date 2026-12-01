# IoT platform benchmark

This project compares HTTP telemetry delivery in FIWARE, ThingsBoard and EdgeX Foundry. A load generator sends readings to one platform at a time through HAProxy. A sink receives platform notifications so you can compare the messages sent, acknowledged, delivered and read back from storage.

## Deploy a platform

The system under test (SUT) runs the platform. The load host runs the generator and sink. You can put both roles on one Linux machine for a local run. In that setup they share CPU, memory and disk.

For FIWARE, run these commands on the SUT from the repository root:

```bash
make -C deploy/fiware pull
make -C deploy/fiware up N=2
make -C deploy/fiware smoke N=2
```

To stop FIWARE and keep its data, run `make -C deploy/fiware down`. The [deployment guide](docs/operations/fresh-host-deployment.md) covers all three platforms and the load host.

## Choose a workflow

| I want to… | Start here |
|---|---|
| Send a reading and inspect the API response | [Yaade walkthrough](yaade/README.md) |
| Choose a workload and inspect its schedule | [Workload plans](workloads/README.md) |
| Understand what the benchmark measures | [Methodology](docs/methodology/README.md) |
| Configure SSH automation through the root `.env` and run a repetition | [Campaign runbook](docs/operations/ordinary-campaign.md) |
| Check a platform before a measured run | [Qualification guide](docs/operations/qualification.md) |
| Watch request rate, latency and resource use | [Monitoring guide](monitoring/README.md) |
| Test a code change | [Development guide](docs/development/README.md) |

The [baseline matrix](results/feasible-campaign/run-matrix.json) lists the planned repetitions. The [W1–W4 matrix](workloads/campaigns/fixed-points-w1-w4/run-matrix.json) covers changes in rate, device count, payload size and replica count.
