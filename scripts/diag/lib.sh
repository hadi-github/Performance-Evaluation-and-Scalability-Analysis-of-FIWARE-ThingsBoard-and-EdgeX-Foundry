# Shared helpers for the diagnostics sessions (sourced). Run from the workstation.
KEY="${SSH_KEY:-$HOME/.ssh/id_ed25519_vps}"
# Deployment addresses come from .env; see scripts/iotbench-env.sh.
_iotbench_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
if [[ -f "$_iotbench_root/.env" ]]; then source "$_iotbench_root/scripts/iotbench-env.sh"; fi
SUT_ALIAS="${SUT_ALIAS:-bench-sut}"; LOAD_ALIAS="${LOAD_ALIAS:-bench-load}"
J=(-o BatchMode=yes -o ConnectTimeout=60 -o ConnectionAttempts=3 -o ServerAliveInterval=15 -o IdentitiesOnly=yes -i "$KEY" -J "${SSH_USER:-root}@${SUT_ALIAS}")
v1() { ssh "${J[@]}" "${SSH_USER:-root}@${LOAD_IP:-192.0.2.20}" "$@"; }
# ConnectionAttempts retries only the TCP/SSH connection, before any remote command runs: never runs a step twice
v2() { ssh -o BatchMode=yes -o ConnectTimeout=60 -o ConnectionAttempts=3 -o ServerAliveInterval=15 "${SSH_USER:-root}@${SUT_ALIAS}" "$@"; }
R=/root/iot-bench-deploy
log() { printf '[%s] %s\n' "$(date -u +%T)" "$*"; }

# collect_run <platform> <plan> <run_id> [mongo_profile_rate]: collectors + run + SUT data next to the run on bench-load
collect_run() {
  local platform=$1 plan=$2 id=$3 prate=${4:-0}
  log "$id: collectors"
  v2 "cd $R && scripts/diag/collect.sh start $platform $id $prate"
  log "$id: run ($plan)"
  v1 "cd $R && scripts/run-with-sink.sh workloads/plans/$plan.json $id results/diag; tail -3 results/diag/$id.run.txt"
  v2 "cd $R && scripts/diag/collect.sh stop $id >/dev/null"
  v2 "cd /root/diag && tar cf - $id" | v1 "mkdir -p $R/results/diag/sut && tar xf - -C $R/results/diag/sut"
}

# explore_run <run_id> [extra benchctl explore flags]
explore_run() {
  local id=$1; shift
  v1 "cd $R/results/diag && ../../bin/benchctl explore -run $id -sink $id.sink.ndjson -cpu sut/$id/cpu.tsv $* | head -14" || true
}

# copy a SUT file into results/diag/sut/<run_id>/ on bench-load
to_v1() { local src=$1 id=$2; v2 "cat $src" | v1 "mkdir -p $R/results/diag/sut/$id && cat > $R/results/diag/sut/$id/$(basename "$src")"; }
