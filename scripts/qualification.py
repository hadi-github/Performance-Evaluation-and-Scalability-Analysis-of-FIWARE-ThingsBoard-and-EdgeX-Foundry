"""Operate one indexed W1–W4 qualification using the existing campaign launcher."""
import argparse
from pathlib import Path
import runpy
import shlex
import subprocess
import sys

import iotbench_config as config


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('list', 'check', 'launch', 'watch'))
    action = parser.parse_args().action
    runner = Path(__file__).with_name('run-workload-campaign.py')
    campaign = runpy.run_path(str(runner))
    rows = campaign['qualification_rows']()
    if action == 'list':
        for row in rows:
            print(row['run_id'], row['platform'], row.get('execution_status', 'NOT_LAUNCH_CLEARED'), sep='\t')
        return 0

    run_id = config.get('IOTBENCH_QUAL_RUN_ID', '')
    matches = [row for row in rows if row['run_id'] == run_id]
    if len(matches) != 1:
        parser.error('set IOTBENCH_QUAL_RUN_ID to one ID from the qualification list')
    row = matches[0]
    if action == 'watch':
        b0 = campaign['load_b0']()
        log = f"{campaign['W_REMOTE_RESULTS']}/runs/{run_id}/generator-progress.log"
        return subprocess.call(['ssh', *b0.transport_options(), b0.LOAD,
                                'tail -n 10 -F -- ' + shlex.quote(log)])

    args = [sys.executable, str(runner), action, '--run-id', run_id, '--platform', row['platform']]
    if action == 'launch':
        receipt = config.get('IOTBENCH_QUAL_RECEIPT', '')
        if not receipt or Path(receipt).name != receipt or receipt in ('.', '..'):
            parser.error('set IOTBENCH_QUAL_RECEIPT to the receipt ID for this run')
        args.extend(['--receipt', receipt, '--execute-reviewed'])
    else:
        args.append('--json')
    return subprocess.call(args)


if __name__ == '__main__':
    sys.exit(main())
