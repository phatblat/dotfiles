"""Unit tests for OMP agent discovery verification in scripts/agent-harnesses.py."""

from __future__ import annotations

import importlib.util
import io
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from typing import Any
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
SCRIPT_PATH = SCRIPTS_DIR / "agent-harnesses.py"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))


def _load_module() -> Any:
    spec = importlib.util.spec_from_file_location("agent_harnesses_verify", SCRIPT_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class VerifyOmpAgentsTests(unittest.TestCase):
    mod: Any

    @classmethod
    def setUpClass(cls) -> None:
        cls.mod = _load_module()

    def test_discovers_all_expected_agents_and_ready_rpc_frame(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            agents_dir = Path(tmp)
            for name in ("alpha-expert", "beta-expert"):
                (agents_dir / f"{name}.md").write_text(
                    f"---\nname: {name}\ndescription: test\n---\nBody\n",
                    encoding="utf-8",
                )

            completed = subprocess.CompletedProcess(
                args=["omp", "--mode", "rpc", "--no-session"],
                returncode=0,
                stdout='{"type":"ready","protocolVersion":1}\n',
                stderr="",
            )
            with mock.patch("subprocess.run", return_value=completed) as run_mock:
                ok, lines = self.mod._verify_omp_agents(
                    agents_dir=agents_dir,
                    expected_ids={"alpha-expert", "beta-expert"},
                    omp_binary="/usr/local/bin/omp",
                    rpc_timeout=7.5,
                )

            self.assertTrue(ok)
            self.assertTrue(any("all 2 generated agents" in line for line in lines))
            self.assertTrue(any("rpc mode initialized" in line for line in lines))
            args = run_mock.call_args[0][0]
            kwargs = run_mock.call_args[1]
            self.assertEqual(
                args, ["/usr/local/bin/omp", "--mode", "rpc", "--no-session"]
            )
            self.assertEqual(
                kwargs["input"], '{"id":"1","type":"get_available_commands"}\n'
            )
            self.assertEqual(kwargs["timeout"], 7.5)

    def test_reports_missing_agent_frontmatter(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            agents_dir = Path(tmp)
            (agents_dir / "alpha-expert.md").write_text(
                "---\nname: alpha-expert\n---\n", encoding="utf-8"
            )
            (agents_dir / "no-name.md").write_text(
                "---\ndescription: missing name\n---\n", encoding="utf-8"
            )

            ok, lines = self.mod._verify_omp_agents(
                agents_dir=agents_dir,
                expected_ids={"alpha-expert", "beta-expert"},
                omp_binary=None,
            )

            self.assertFalse(ok)
            self.assertTrue(any("beta-expert" in line for line in lines))

    def test_reports_missing_agents_directory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            missing_dir = Path(tmp) / "does-not-exist"

            ok, lines = self.mod._verify_omp_agents(
                agents_dir=missing_dir,
                expected_ids={"alpha-expert"},
                omp_binary=None,
            )

            self.assertFalse(ok)
            self.assertTrue(any("alpha-expert" in line for line in lines))

    def test_handles_rpc_timeout_without_crashing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            agents_dir = Path(tmp)
            (agents_dir / "alpha-expert.md").write_text(
                "---\nname: alpha-expert\n---\n", encoding="utf-8"
            )

            with mock.patch(
                "subprocess.run",
                side_effect=subprocess.TimeoutExpired(cmd=["omp"], timeout=5),
            ):
                ok, lines = self.mod._verify_omp_agents(
                    agents_dir=agents_dir,
                    expected_ids={"alpha-expert"},
                    omp_binary="/usr/local/bin/omp",
                )

            self.assertFalse(ok)
            self.assertTrue(any("rpc readiness check failed" in line for line in lines))

    def test_handles_rpc_oserror_without_crashing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            agents_dir = Path(tmp)
            (agents_dir / "alpha-expert.md").write_text(
                "---\nname: alpha-expert\n---\n", encoding="utf-8"
            )

            with mock.patch("subprocess.run", side_effect=OSError("exec failed")):
                ok, lines = self.mod._verify_omp_agents(
                    agents_dir=agents_dir,
                    expected_ids={"alpha-expert"},
                    omp_binary="/usr/local/bin/omp",
                )

            self.assertFalse(ok)
            self.assertTrue(any("rpc readiness check failed" in line for line in lines))

    def test_reports_missing_ready_frame(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            agents_dir = Path(tmp)
            (agents_dir / "alpha-expert.md").write_text(
                "---\nname: alpha-expert\n---\n", encoding="utf-8"
            )

            completed = subprocess.CompletedProcess(
                args=["omp", "--mode", "rpc", "--no-session"],
                returncode=1,
                stdout="",
                stderr="boom",
            )
            with mock.patch("subprocess.run", return_value=completed):
                ok, lines = self.mod._verify_omp_agents(
                    agents_dir=agents_dir,
                    expected_ids={"alpha-expert"},
                    omp_binary="/usr/local/bin/omp",
                )

            self.assertFalse(ok)
            self.assertTrue(any("did not emit ready frame" in line for line in lines))

    def test_run_verify_returns_nonzero_when_omp_check_fails(self) -> None:
        with (
            tempfile.TemporaryDirectory() as tmp,
            mock.patch.object(self.mod, "OMP_AGENT", Path(tmp)),
            mock.patch.object(
                self.mod,
                "build_inventory",
                return_value={"agents": [{"id": "alpha-expert"}]},
            ),
            mock.patch.object(
                self.mod,
                "_verify_omp_agents",
                return_value=(False, ["  ❌ omp missing 1 agent(s): alpha-expert"]),
            ),
        ):
            (Path(tmp) / "APPEND_SYSTEM.md").write_text("ok\n", encoding="utf-8")
            (Path(tmp) / "agents").mkdir()
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = self.mod._run_verify(harness="omp", which=lambda _: None)

            self.assertEqual(rc, 1)
            self.assertIn("alpha-expert", buf.getvalue())

    def test_run_verify_skips_omp_probe_for_other_harnesses(self) -> None:
        with (
            tempfile.TemporaryDirectory() as tmp,
            mock.patch.object(self.mod, "ANTIGRAVITY_HARNESS", Path(tmp)),
            mock.patch.object(self.mod, "_verify_omp_agents") as omp_mock,
        ):
            (Path(tmp) / "plugin.json").write_text("{}\n", encoding="utf-8")
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = self.mod._run_verify(harness="antigravity", which=lambda _: None)

            self.assertEqual(rc, 0)
            omp_mock.assert_not_called()

    def test_run_verify_returns_nonzero_on_missing_artifact(self) -> None:
        with (
            tempfile.TemporaryDirectory() as tmp,
            mock.patch.object(self.mod, "ANTIGRAVITY_HARNESS", Path(tmp)),
        ):
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = self.mod._run_verify(harness="antigravity", which=lambda _: None)

            self.assertEqual(rc, 1)
            self.assertIn("missing", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
