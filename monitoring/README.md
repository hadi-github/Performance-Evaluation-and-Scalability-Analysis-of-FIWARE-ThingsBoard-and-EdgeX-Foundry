# Monitor a benchmark

Prometheus collects metrics on the load-generator host. Grafana displays them alongside the generator's request rate and latency. On the system under test (SUT), exporters report host, container and platform metrics. Run the commands below from the repository root on the indicated host.

## 1. Start monitoring on the load host

For a first installation, copy the settings:

```sh
cp -n .env.example .env
cp -n monitoring/.env.example monitoring/.env
chmod 600 monitoring/.env
```

In the root `.env`, set `IOTBENCH_SUT_IP` and `IOTBENCH_LOAD_IP` to the addresses for your deployment. In `monitoring/.env`, set `GF_ADMIN_PASSWORD` before starting Grafana. The monitoring stack uses CPU 3 by default. Change `MONITORING_CPUSET` if your host uses a different CPU layout.

```sh
scripts/monitoring.sh up
```

Open Grafana at `http://<load-host>:3000` and sign in as `admin`. Prometheus is available on the load host at `http://127.0.0.1:9090`.

## 2. Start exporters on the SUT

Start the platform first so its Docker network exists. On a Linux SUT with systemd, install the exporter firewall rules and container metrics timer once. Supply the load host's IP as seen by the SUT:

```sh
read -rp 'Load host IP: ' load_ip
sudo env ALLOW_FROM="${load_ip:?enter the load host IP}" scripts/monitoring.sh exporters-install
scripts/monitoring.sh exporters-up fiware
```

Use `thingsboard`, `fiware` or `edgex` to match the active platform. For ThingsBoard, set `TB_PROJECT` to its Compose project name if it differs from `tb`. When switching platforms, run `scripts/monitoring.sh exporters-down` before starting the next exporter profile.

On a single machine, the two stacks both use ports 9100 and 8089. For a local preview, start only the load-host stack. Separate SUT host and container panels require distinct scrape targets.

## 3. Check the dashboard

On the load host, run `scripts/monitoring.sh check`. It validates the Prometheus configuration and lists each target’s job, instance address and scrape health. Look for **up** on the active platform's targets. Exporters for stopped platforms can show **down**.

Open **IoT benchmark overview** in Grafana. Select your platform and the time range of the run. Start with workload delivery and latency, then check SUT CPU, memory and the platform's queue or database panels. For a manual `benchctl run`, add `-prom-rw http://127.0.0.1:9090/api/v1/write` on the load host to populate the k6 panels. Select that run in the dashboard's run filter.

## Reload or stop

After editing the scrape template or rules, run these commands on the load host:

```sh
python3 scripts/render-prometheus.py
scripts/monitoring.sh reload
scripts/monitoring.sh check
```

To stop monitoring, run `scripts/monitoring.sh down` on the load host and `scripts/monitoring.sh exporters-down` on the SUT. Grafana and Prometheus keep their named data volumes.
