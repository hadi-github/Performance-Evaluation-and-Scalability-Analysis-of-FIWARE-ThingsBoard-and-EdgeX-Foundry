"""Offline tests for the .env configuration layer and plan rebasing.

Invariant under test: moving the testbed to new addresses must not change what
is measured. Rebasing may change `target` and nothing else.

Place this file in <repo>/tests/. Run from the repo root:
    python -m unittest discover -s tests -v
"""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'scripts'
sys.path.insert(0, str(SCRIPTS))

import iotbench_config as cfg  # noqa: E402
import iotbench_plan_overlay as overlay  # noqa: E402

NEW_HOST = '10.20.30.40'

# Synthetic plan. 192.0.2.0/24 is the documentation-only range (RFC 5737), so
# no real address is committed. If rewrite_target() rejects this shape, copy a
# real plan into tests/fixtures/ with the host scrubbed and load that instead.
PLAN = {
    'devices': 100,
    'seed': 42,
    'adapter': 'fiware',
    'payload': {'attributes': 3},
    'schedule': {'type': 'constant', 'rate': 50, 'duration_s': 60},
    'request_timeout_ms': 5000,
    'connection': 'keepalive',
    'health': {'path': '/version'},
    'target': {
        'base_url': 'http://192.0.2.1:1026',
        'north_url': 'http://192.0.2.1:4041',
        'south_url': 'http://192.0.2.1:7896',
    },
}


def clean_env(**overrides):
    """The real environment with every IOTBENCH_* variable removed.

    The developer's shell may have `.env` exported. Tests must not inherit it,
    or they would assert against whatever machine happens to be configured.
    """
    env = {k: v for k, v in os.environ.items() if not k.startswith('IOTBENCH_')}
    env.update(overrides)
    return env


def config_value(expr, **env):
    """Evaluate a snippet against a freshly imported `iotbench_config`.

    A subprocess is needed because the module reads the environment at import
    time. (Refactoring it to a pure load_config(environ, env_file) would remove
    the need for this helper.)
    """
    out = subprocess.run(
        [sys.executable, '-c',
         'import sys, json; sys.path.insert(0, "scripts");'
         'import iotbench_config as c; print(json.dumps(' + expr + '))'],
        cwd=ROOT, capture_output=True, text=True, env=clean_env(**env))
    if out.returncode != 0:
        raise AssertionError(out.stderr)
    return json.loads(out.stdout)


class EnvFileTest(unittest.TestCase):
    """Precedence contract: real environment > .env file > built-in default."""

    def test_env_file_is_read_when_variable_absent(self):
        with tempfile.TemporaryDirectory() as d:
            env = pathlib.Path(d) / '.env'
            env.write_text('IOTBENCH_SUT_IP=10.9.9.9\n')
            got = config_value('c.SUT_IP', IOTBENCH_ENV_FILE=str(env))
            self.assertEqual(got, '10.9.9.9')

    def test_real_environment_beats_env_file(self):
        # A one-off `IOTBENCH_SUT_IP=x ./cmd` must win over the file.
        with tempfile.TemporaryDirectory() as d:
            env = pathlib.Path(d) / '.env'
            env.write_text('IOTBENCH_SUT_IP=10.9.9.9\n')
            got = config_value('c.SUT_IP', IOTBENCH_ENV_FILE=str(env),
                               IOTBENCH_SUT_IP='10.1.1.1')
            self.assertEqual(got, '10.1.1.1')

    def test_import_does_not_pollute_the_environment(self):
        # A child process must not inherit .env values it did not ask for.
        with tempfile.TemporaryDirectory() as d:
            env = pathlib.Path(d) / '.env'
            env.write_text('IOTBENCH_SUT_IP=10.9.9.9\n')
            out = subprocess.run(
                [sys.executable, '-c',
                 'import sys, os; sys.path.insert(0, "scripts");'
                 'import iotbench_config;'
                 'print(os.environ.get("IOTBENCH_SUT_IP", "<unset>"))'],
                cwd=ROOT, capture_output=True, text=True,
                env=clean_env(IOTBENCH_ENV_FILE=str(env)))
            self.assertEqual(out.stdout.strip(), '<unset>', out.stderr)


class TargetForTest(unittest.TestCase):
    """Ports are part of the workload definition; moving hosts keeps them."""

    def test_qualified_ports_are_kept(self):
        self.assertEqual(cfg.target_for('thingsboard', NEW_HOST),
                         {'base_url': f'http://{NEW_HOST}:8080'})
        self.assertEqual(cfg.target_for('fiware', NEW_HOST),
                         {'base_url': f'http://{NEW_HOST}:1026',
                          'north_url': f'http://{NEW_HOST}:4041',
                          'south_url': f'http://{NEW_HOST}:7896'})
        self.assertEqual(cfg.target_for('edgex', NEW_HOST),
                         {'base_url': f'http://{NEW_HOST}:59986',
                          'metadata_url': f'http://{NEW_HOST}:59881',
                          'ingress_url': f'http://{NEW_HOST}:59986'})


class RebasePlanTest(unittest.TestCase):
    """Rebasing may change `target` and nothing else."""

    def test_rebase_changes_only_target(self):
        out = overlay.rewrite_target(PLAN, NEW_HOST)
        # Oracle is built from the input plan and literal ports, not from
        # helpers in the code under test. Covers: only target changed, ports
        # preserved, every workload field untouched.
        expected = {**PLAN, 'target': {
            'base_url': f'http://{NEW_HOST}:1026',
            'north_url': f'http://{NEW_HOST}:4041',
            'south_url': f'http://{NEW_HOST}:7896',
        }}
        self.assertEqual(out, expected)

    def test_original_is_not_mutated(self):
        before = json.dumps(PLAN, sort_keys=True)
        overlay.rewrite_target(PLAN, NEW_HOST)
        self.assertEqual(json.dumps(PLAN, sort_keys=True), before)

    # --- CLI: the real entry point -----------------------------------------

    def run_verify(self, candidate):
        """Run `rebase-plan.py ORIGINAL CANDIDATE --verify` hermetically."""
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)
            orig, cand = d / 'orig.json', d / 'cand.json'
            orig.write_text(json.dumps(PLAN))
            cand.write_text(json.dumps(candidate))
            return subprocess.run(
                [sys.executable, str(SCRIPTS / 'rebase-plan.py'),
                 str(orig), str(cand), '--verify'],
                cwd=ROOT, capture_output=True, text=True,
                env=clean_env(IOT_BENCH_PREBUILT_DIR='/nonexistent'))

    def test_cli_verify_accepts_a_clean_rebase(self):
        p = self.run_verify(overlay.rewrite_target(PLAN, NEW_HOST))
        self.assertEqual(p.returncode, 0, p.stderr)

    def test_cli_verify_rejects_tampering(self):
        tampered = overlay.rewrite_target(PLAN, NEW_HOST)
        tampered['devices'] = 2000
        p = self.run_verify(tampered)
        self.assertEqual(p.returncode, 1, p.stderr)
        # Rejected *because of the tampered field*, not a missing file or dir.
        # ADJUST if the script words its error differently: run it once by hand
        # and assert on a fragment of the real message.
        self.assertIn('devices', p.stdout + p.stderr)


class ConfigureScriptTest(unittest.TestCase):
    """configure-from-env.sh --check: validation only, never writes."""

    SCRIPT = SCRIPTS / 'configure-from-env.sh'

    def run_check(self, env_text):
        with tempfile.TemporaryDirectory() as d:
            env = pathlib.Path(d) / '.env'
            env.write_text(env_text)
            return subprocess.run(
                ['bash', str(self.SCRIPT), '--check'], cwd=ROOT,
                capture_output=True, text=True,
                env=clean_env(IOTBENCH_ENV_FILE=str(env)))

    def test_rejects_bad_port(self):
        p = self.run_check('IOTBENCH_SSH_PORT_LOAD=notaport\n')
        self.assertNotEqual(p.returncode, 0)
        self.assertIn('invalid port', p.stderr)

    def test_rejects_missing_key(self):
        p = self.run_check('IOTBENCH_SSH_KEY=/nonexistent/key\n')
        self.assertNotEqual(p.returncode, 0)
        self.assertIn('not a file', p.stderr)

    def test_key_permissions(self):
        cases = [(0o600, True), (0o644, False)]
        for mode, ok in cases:
            with self.subTest(mode=oct(mode)), \
                    tempfile.NamedTemporaryFile() as k:
                os.chmod(k.name, mode)
                p = self.run_check(f'IOTBENCH_SSH_KEY={k.name}\n')
                if ok:
                    self.assertEqual(p.returncode, 0, p.stderr)
                else:
                    self.assertNotEqual(p.returncode, 0)
                    self.assertIn('too open', p.stderr)

    def test_check_writes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            out = pathlib.Path(d) / 'cfg'
            p = self.run_check(f'IOTBENCH_SSH_CONFIG={out}\n')
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertFalse(out.exists())


if __name__ == '__main__':
    unittest.main()
