# Deploy, qualify and run

| Task | Instructions |
|---|---|
| Start a platform and load generator on one or two servers | [Deploy the benchmark](fresh-host-deployment.md) |
| Configure the controller’s SSH connections | [Configure SSH access](ordinary-campaign.md#configure-ssh-access) |
| Select a W1–W4 qualification, start it and watch progress | [Run a qualification](qualification.md) |
| Collect a baseline measurement | [Run one repetition](ordinary-campaign.md#run-one-repetition) |

If a run stalls, first check which host stopped making progress. On the SUT, use `make ps` and `make logs` in the platform directory. On the load host, run `scripts/monitoring.sh check` and inspect the target table for the active platform. After capture, use the run’s evidence directory to distinguish missing messages from incomplete instrumentation.
