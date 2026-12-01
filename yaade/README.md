# Check a platform with Yaade

Yaade lets you send the platform's API requests one at a time. Each collection creates a test device, sends a temperature reading, reads it back and deletes the device.

Start the platform using the [deployment guide](../docs/operations/fresh-host-deployment.md). You need a running Yaade instance and Python 3. Choose a SUT address that the **Yaade server** can reach. If Yaade runs in a container, localhost refers to that container.

From the repository root, set the Yaade connection and build the collection for your platform:

```bash
export YAADE_URL=http://localhost:9339  # change to your Yaade URL
export YAADE_USER=admin
read -rsp 'Yaade password: ' YAADE_PASSWORD && echo
export YAADE_PASSWORD
read -rp 'SUT hostname or IP: ' SUT_HOST
python3 yaade/build_collections.py --sut-host "${SUT_HOST:?enter the platform host}" fiware
```

Choose `fiware`, `thingsboard` or `edgex`. Rebuilding replaces the existing collection with the same name, including any edits made in Yaade. The ThingsBoard collection signs in with the demo tenant.

In Yaade, open the **IoT bench** collection for your platform, select the **sut** environment and send the numbered requests in order. Each request saves the IDs or tokens that the next one needs. For FIWARE, for example, the send step writes through the IoT Agent and the read step gets the device's entity from Orion.

Before sending the cleanup requests, compare `value` in the Yaade environment with `fiware_last_value`, `tb_last_value` or `edgex_last_value` for the selected platform. They should match.

To run every step and check equality automatically, choose **Run full workflow** in Yaade or use the terminal:

```bash
python3 yaade/run_workflow.py fiware
unset YAADE_PASSWORD
```
