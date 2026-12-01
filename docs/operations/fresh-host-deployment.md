# Deploy the IoT benchmark

The **system under test (SUT)** runs one IoT platform. The **load generator** runs `benchctl`, which drives k6, and can also run a sink to receive telemetry forwarded by the platform.

| Layout | Where to run the steps | Address the generator uses for the SUT |
|---|---|---|
| Two servers | Run the SUT steps on the platform server and the generator steps on the load server. | The SUT's address on the network shared by the servers. |
| One server | Run both sets of steps in the same checkout, using separate terminals. | `localhost` with the default port bindings and the generator's host-networked k6 container. |

On one server, the platform and generator share CPU, memory and I/O. Record the layout when reporting performance results.

## Prepare the checkout

On each participating server, install Linux, Git and Docker Engine with Compose v2. The SUT also needs Bash, Make, curl and jq. To build the generator on the load server, install the Go version specified in [go.mod](../../go.mod). The user running the commands needs access to Docker.

Clone the repository on each server and use the same revision for both roles. Start each command block at the repository root unless it says otherwise.

```sh
git clone https://github.com/hadi-github/Performance-Evaluation-and-Scalability-Analysis-of-FIWARE-ThingsBoard-and-EdgeX-Foundry.git iot-bench
cd iot-bench
git rev-parse HEAD
```

## SUT — start one platform

Choose one block below. Each platform has a Makefile and its own `.env` for port bindings and resource limits. Run `make env` in its directory first if you want to edit those settings before startup. The examples use two replicas (`N=2`), which places the platform pool on logical CPUs 4 and 5 by default. The host needs CPUs 0–5 available and enough memory for the stack. `make up` checks the rendered resource limits before starting services.

**ThingsBoard.** The install step initializes the database schema on first use. Keep `TB_LOAD_DEMO=true` for the initial install if you want to run the supplied smoke test, which uses the demo tenant.

```sh
cd deploy/thingsboard
make install
make up N=2
make smoke N=2
```

**FIWARE.** The smoke test provisions a device, sends UltraLight HTTP readings and checks the final value in Orion.

```sh
cd deploy/fiware
make pull
make up N=2
make smoke N=2
```

**EdgeX Foundry.** Build the NATS-enabled services before starting the stack. The build needs access to the upstream sources and a Go module proxy.

```sh
cd deploy/edgex
make build
make up N=2
make smoke N=2
```

In the selected platform directory, use `make ps` to inspect services and `make logs` to follow startup. Use `make down` there before switching platforms. It preserves the data volumes.

## Load generator — build and verify

Run these commands on the server that will generate traffic. On a single server, open another terminal at the repository root.

```sh
mkdir -p bin
go build -o bin/benchctl ./cmd/benchctl
go build -o bin/fixture-target ./cmd/fixture-target
go build -o bin/sink ./cmd/sink
```

To check the generator independently, start the fixture in this terminal and leave it running.

```sh
./bin/fixture-target -addr 127.0.0.1:18080 -out "$(mktemp)"
```

In a second terminal on the same generator host, run the fixture plan from the repository root.

```sh
./bin/benchctl run -plan workloads/plans/fixture-smoke.json \
  -results "$(mktemp -d)" -cpuset 0-1 -env GOGC=400
```

Look for `VALID` in the summary, then stop the fixture with Ctrl-C. This checks the generator and its k6 container against a local endpoint.

## Connect the two roles

Copy the platform’s smoke plan from `workloads/plans/`. In **every URL under `target`**, replace the example host with your SUT address and preserve the port and path. FIWARE sends telemetry through `south_url` and EdgeX through `ingress_url`. Both also use other URLs during setup and read-back.

From the load generator, check that HAProxy responds on the same host:

```bash
SUT_HOST=localhost   # On two servers, use the SUT address.
(set -o pipefail; curl -fsS "http://${SUT_HOST}:8404/stats;csv" | sed -n '1,5p')
```

The response should begin with the HAProxy statistics header. The default published ports are listed below.

| Platform | Telemetry ingress | Provisioning and inspection |
|---|---|---|
| ThingsBoard | 8080 (HTTP device API) | 8080 (REST API and UI) |
| FIWARE | 7896 (UltraLight HTTP) | 4041 (IoT Agent), 1026 (Orion) |
| EdgeX Foundry | 59986 (device-rest) | 59881 (core-metadata), 59880 (core-data) |

**Optional outbound delivery.** On the load generator, start `./bin/sink -addr :18090 -out "$(mktemp)"` in its own terminal. Use the generator's network address for the return path. On one server, choose a host interface address reachable from the platform's Docker containers. Inside a container, `localhost` refers to the container itself.

For ThingsBoard or FIWARE, run the following from the repository root in Bash. Replace both placeholders and select the running platform. The helper requires Python 3, curl and jq, and uses the default platform API ports.

```sh
SUT='<sut-address>' SINK_URL='http://<generator-address>:18090' \
  scripts/outbound.sh fiware   # or thingsboard
```

For EdgeX, set `SINK_URL=http://<generator-address>:18090` in `deploy/edgex/.env`, then run `COMPOSE_PROFILES=export make up N=2` in that directory. To verify the return path, send telemetry through the selected platform and check the sink's output file on the generator for the corresponding records.

For optional metrics, see the [monitoring setup](../../monitoring/README.md). If you use the repository's SSH-based campaign tooling, set the role addresses, aliases, SSH settings and paths for your deployment in a private root `.env` before using the [SSH setup in the campaign runbook](ordinary-campaign.md#configure-ssh-access).
