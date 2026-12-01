# Check a change locally

From the repository root, choose the check for the code you changed.

| Change | Command |
|---|---|
| Go generator, sink, or analysis | `make check` |
| Python host configuration or dispatch checks | `make test-python-short` |
| Campaign launcher, reconciliation, or other Python tools | `make test-python` |
| JavaScript workload adapters | `make test-node` |

Use the Go version in `go.mod`. Docker-dependent tests may skip when Docker is unavailable. For a running platform, use the deployment guide’s smoke test to check the ingestion path. For a measured run, use the [campaign runbook](../operations/ordinary-campaign.md).

The generator writes a manifest and a per-message ledger. When investigating missing deliveries, match the run ID and sequence number across the request, sink and history records.
