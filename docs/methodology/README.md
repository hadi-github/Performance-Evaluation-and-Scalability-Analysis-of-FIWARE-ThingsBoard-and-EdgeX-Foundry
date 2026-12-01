# How the IoT benchmark works

We send the same stream of HTTP telemetry to FIWARE, ThingsBoard and EdgeX Foundry, one platform at a time. For each message we ask three questions. Did the platform acknowledge it? Did it reach the receiving service (the sink)? Could we read it back from storage after the run?

## Workloads

The load generator schedules requests at a fixed rate across all devices and cycles through the device IDs. A slow response does not postpone the next scheduled request. Each run has five minutes of warm-up followed by ten minutes of measurement at the same rate.

| Workload | Devices | Total messages/s | Extra logical payload | Replicas per replicated service |
|---|---:|---:|---:|---:|
| B0 · baseline | 1,000 | 25 | 0 bytes | 2 |
| W1 · higher rate | 1,000 | 50 | 0 bytes | 2 |
| W2 · more devices | 2,000 | 25 | 0 bytes | 2 |
| W3 · larger messages | 1,000 | 25 | 1,024 bytes | 2 |
| W4 · fewer replicas | 1,000 | 25 | 0 bytes | 1 |

At baseline, each device sends once every 40 seconds, for 15,000 planned messages during measurement. In W2, doubling the number of devices doubles that interval. W3 adds application data before each platform encodes its HTTP body, so the extra bytes on the wire can differ. W4 keeps HAProxy and the same two application CPU cores as B0. Removing a replica also reduces the combined configured memory limit.

## Load generator

On the load host, inspect a plan with `bin/benchctl resolve -plan <plan.json>`. For a measured repetition, use the campaign launcher, which coordinates the generator, platform and sink. The run manifest records the resolved settings. See the [example plans](../../workloads/plans/) and [run instructions](../operations/ordinary-campaign.md).

## Measuring delivery

The generator assigns each message a run ID and sequence number. We use that pair to match its HTTP outcome, sink receipts and stored records. A request can time out and still reach the sink. A successful HTTP response can arrive even when the message never reaches the sink. History read-back shows which messages were visible when queried. It cannot establish when a database committed them.

For each message received by the cutoff, delivery latency is the time from **application dispatch to the first complete sink receipt**. Both timestamps come from the load host. The generator timestamps just before invoking HTTP, after preparing the payload. The sink timestamps after reading the entire body. Dispatch timestamps have millisecond resolution. We also record the time from scheduled send to actual dispatch so generator delays are visible.

## Reading a result

1. **Check the offered load.** Compare actual dispatches with the schedule. A generator that drops requests or sends them in bursts changes the experiment. Check request accounting, dispatch timing, clock continuity and capture health against the run’s policy. The [baseline protocol](dispatch-contract.md) gives the exact acceptance limits.
2. **Count deliveries.** Report planned, dispatched and received-by-cutoff counts together. Count late, duplicate and unexpected messages separately. The ordinary campaign uses a 900-second drain ceiling relative to the measurement window, a 30-second quiet interval at cutoff and a further 30 seconds of late observation. A receipt first seen after cutoff stays in the late count.
3. **Report latency per repetition.** Compute nearest-rank p50, p95 and p99 from the first on-time receipt for each message scheduled in the measurement phase. If 900 of 1,000 dispatched messages arrive by cutoff, the p99 describes those 900. Report the 100 missing alongside it. With no receipts, latency is undefined. Report warm-up separately.
4. **Interpret failures and resource use.** A platform error during a healthy capture is a result. A sink overflow makes delivery accounting unreliable. A failed history export leaves storage unassessed. For CPU cost, use counter differences from the same container at the phase boundaries and report the denominator.

Report each repetition separately, then compare platforms under the same workload. Report variation, failed attempts and any reused database state. B0 planned five attempts per platform. W1–W4 have a [separate run matrix](../../workloads/campaigns/fixed-points-w1-w4/run-matrix.json). These fixed loads support comparisons at the tested settings. A maximum sustainable throughput claim would require a load sweep.
