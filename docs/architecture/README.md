# System design

The load generator sends HTTP telemetry to one platform at a time. HAProxy forwards each request to an application replica. The platform returns an HTTP response, forwards telemetry to a sink on the load host, and exposes storage for later inspection.

| Platform | Ingestion and processing | History |
|---|---|---|
| FIWARE | The UltraLight IoT Agent updates Orion. Orion subscriptions feed the sink and QuantumLeap. | Orion keeps current context in MongoDB. The benchmark’s history deployment uses QuantumLeap and TimescaleDB. |
| ThingsBoard | HTTP transport accepts device telemetry. Kafka connects the transport, core and rule engine. A rule-chain action forwards telemetry to the sink. | The benchmark reads stored telemetry from PostgreSQL. |
| EdgeX Foundry | Device REST publishes events on NATS. Core Data and the HTTP export service consume them. | Core Data writes events to PostgreSQL. |

The load generator and sink share a clock, so we can measure elapsed time from sending a request to receiving the first complete forwarded message. A separate history read checks which messages the platform stored. See the [measurement guide](../methodology/README.md).

In the baseline, the replicated services share two CPU cores. HAProxy and the supporting services use separate cores. For a local deployment both roles can share a host. Record that choice because the generator then competes with the platform for resources.
