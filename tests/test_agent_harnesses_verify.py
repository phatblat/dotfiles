"""Unit tests for OMP agent discovery verification in scripts/agent-harnesses.py."""

from __future__ import annotations

import importlib.util
import subprocess
import sys
import tempfile
import unittest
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
    def setUp(self) -> None:
        self.mod = _load_module()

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
                )

            self.assertTrue(ok)
            self.assertTrue(any("all 2 generated agents" in line for line in lines))
            self.assertTrue(any("rpc mode initialized" in line for line in lines))
            args = run_mock.call_args[0][0]
            self.assertEqual(
                args, ["/usr/local/bin/omp", "--mode", "rpc", "--no-session"]
            )

    def test_reports_missing_agent_frontmatter(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            agents_dir = Path(tmp)
            (agents_dir / "alpha-expert.md").write_text(
                "---\nname: alpha-expert\n---\n", encoding="utf-8"
            )

            ok, lines = self.mod._verify_omp_agents(
                agents_dir=agents_dir,
                expected_ids={"alpha-expert", "beta-expert"},
                omp_binary=None,
            )

            self.assertFalse(ok)
            self.assertTrue(any("beta-expert" in line for line in lines))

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


if __name__ == "__main__":
    unittest.main()
