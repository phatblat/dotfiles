"""Capability schema, registry, and divergence register for harness parity.

Copyright: Ben Chatelain. Apache 2.0.

Split out of ``scripts/agent-harnesses.py`` so these capability facts stay
agent-editable while the generator (control plane, see ``[control_plane]`` in
``~/.config/ness/policy.toml``) remains human-only.

Vocabulary, enforced by ``validate_registry()`` and switched on by the
renderers in ``harness_docs.py``:

``parity``
    Our alignment state for one (harness, capability): ``aligned`` (does it the
    shared way, nothing owed), ``partial`` (works but incomplete or
    unverified), ``divergent`` (permanent upstream difference, never to be
    closed), ``blocked`` (cannot do it yet, upstream-dependent), ``absent`` (no
    such surface and we do not emulate), ``unknown`` (not researched).
``mode``
    How it is achieved: ``native``, ``adapter``, ``emulated``, ``shared``,
    ``none``.
``evidence.kind``
    How we know: ``probe`` (deterministic local check), ``docs`` (upstream
    documentation), ``source`` (upstream source read), ``runtime`` (observed in
    a live session), ``local`` (inspected local generated artifacts), ``none``
    (unresearched).
"""

from __future__ import annotations

from dataclasses import dataclass, field

from harness_drift import PROBE_KINDS
from harness_paths import HARNESSES

PARITY_STATES = ("aligned", "partial", "divergent", "blocked", "absent", "unknown")
MODES = ("native", "adapter", "emulated", "shared", "none")
EVIDENCE_KINDS = ("probe", "docs", "source", "runtime", "local", "none")
PRIORITIES = ("p0", "p1", "p2")


@dataclass(frozen=True)
class Evidence:
    """How a capability cell's claim was checked."""

    kind: str  # probe|docs|source|runtime|local|none
    ref: str = ""  # doc URL, source permalink, or probe kind
    version: str = ""  # harness CLI version the claim was checked against
    date: str = ""  # YYYY-MM-DD


@dataclass(frozen=True)
class Cell:
    """One (harness, capability) intersection."""

    parity: str  # see module docstring
    mode: str = "none"
    surface: str = ""  # the native config key/file that expresses it
    artifacts: tuple[str, ...] = ()  # display paths of generated artifacts
    evidence: Evidence = Evidence("none")
    note: str = ""
    next_action: str = ""
    divergence: str = ""  # divergence id, required iff parity == "divergent"
    probe: dict[str, str] | None = None


@dataclass(frozen=True)
class Capability:
    """One thing the shared harness wants from every harness."""

    id: str  # "<domain>.<name>"
    domain: str
    title: str
    priority: str  # p0|p1|p2
    contract: str  # what the shared harness wants from this capability
    canonical: tuple[str, ...] = ()  # shared source-of-truth display paths
    verify: str = ""  # command that checks it
    porting: str = ""  # portability guidance across harnesses
    note: str = ""
    cells: dict[str, Cell] = field(default_factory=dict)  # slug -> Cell


@dataclass(frozen=True)
class Divergence:
    """A permanent product-level difference, never a gap and never owed work."""

    id: str
    title: str
    capability: str
    reason: str  # why it will not converge
    coping: str  # how the shared harness lives with it
    evidence: Evidence


# Ordered domain id -> human title. Adding a key renders another page; see
# `render_all()` in scripts/agent-harnesses.py.
DOMAINS: dict[str, str] = {
    "instructions": "Instructions",
    "skills": "Skills",
    "commands": "Commands",
    "agents": "Agents",
    "hooks": "Hooks",
    "permissions": "Permissions",
    "mcp": "MCP",
    "models": "Models",
    "sessions": "Sessions",
    "providers": "Providers",
    "profiles": "Profiles",
    "ui": "UI",
    "maintenance": "Maintenance",
}

# How each harness is treated by this repository, rendered as the Role column of
# the index page.
HARNESS_ROLES: dict[str, dict[str, str]] = {
    "claude": {"role": "supported peer", "maintenance": "generated"},
    "codex": {"role": "supported peer", "maintenance": "generated"},
    "opencode": {"role": "new port", "maintenance": "generated"},
    "pi": {"role": "new port", "maintenance": "generated"},
    "omp": {"role": "tracked port", "maintenance": "generated"},
    "antigravity": {"role": "tracked port", "maintenance": "generated"},
    "crush": {"role": "new port", "maintenance": "generated"},
}

# The 7 migrated features were state-verified against local generated artifacts
# on this date. Never reuse it for a cell nobody rechecked then.
_LOCAL_2026_06_27 = Evidence(kind="local", date="2026-06-27")
# Probe-backed cells this restructure verified by running the probe.
_PROBED_2026_08_29 = "2026-08-29"
_PROBED_2026_09_15 = "2026-09-15"
_PROBED_2026_10_16 = "2026-10-16"
_PROBED_2026_10_29 = "2026-10-29"
_PROBED_2026_11_08 = "2026-11-08"

_SHARED = "~/.agents/harness"
_SAFETY = "~/.config/ness/policy.toml"


def _exists(path: str) -> dict[str, str]:
    """A `file_exists` probe over a HOME-relative path."""
    return {"kind": "file_exists", "path": path}


def _contains(path: str, pattern: str) -> dict[str, str]:
    """A `file_contains` probe over a HOME-relative path."""
    return {"kind": "file_contains", "path": path, "pattern": pattern}


CAPABILITIES: list[Capability] = [
    Capability(
        id="instructions.global",
        domain="instructions",
        title="Global harness instructions",
        priority="p0",
        contract="Global harness instructions load for every session.",
        canonical=("~/.agents/harness/instructions.md",),
        verify="python3 scripts/agent-harnesses.py validate",
        cells={
            "claude": Cell(
                parity="aligned",
                mode="adapter",
                artifacts=("~/.claude/CLAUDE.md", _SHARED),
                evidence=Evidence(
                    kind="probe", ref="file_contains", date=_PROBED_2026_10_16
                ),
                probe=_contains(
                    ".claude/CLAUDE.md", r"@~/\.agents/harness/instructions\.md"
                ),
            ),
            "codex": Cell(
                parity="aligned",
                mode="shared",
                artifacts=("~/.codex/AGENTS.md", _SHARED),
                evidence=Evidence(
                    kind="probe", ref="file_contains", date=_PROBED_2026_10_16
                ),
                probe=_contains(
                    ".codex/AGENTS.md", r"\.agents/harness/instructions\.md"
                ),
            ),
            "opencode": Cell(
                parity="aligned",
                mode="shared",
                artifacts=(_SHARED,),
                evidence=Evidence(
                    kind="probe", ref="file_exists", date=_PROBED_2026_08_29
                ),
                probe=_exists(".agents/harness/instructions.md"),
            ),
            "pi": Cell(
                parity="aligned",
                mode="shared",
                artifacts=("~/.pi/agent/AGENTS.md", _SHARED),
                evidence=Evidence(
                    kind="probe", ref="file_exists", date=_PROBED_2026_08_29
                ),
                probe=_exists(".pi/agent/AGENTS.md"),
            ),
            "omp": Cell(
                parity="aligned",
                mode="native",
                artifacts=("~/.omp/agent/APPEND_SYSTEM.md",),
                evidence=Evidence(
                    kind="probe", ref="file_exists", date=_PROBED_2026_08_29
                ),
                note="inlined shared harness instructions + compaction contract",
                probe=_exists(".omp/agent/APPEND_SYSTEM.md"),
            ),
            "antigravity": Cell(
                parity="aligned",
                mode="adapter",
                surface="rules/AGENTS.md",
                artifacts=(
                    "~/.agents/harness/adapters/antigravity/rules/AGENTS.md",
                    "~/.agents/harness/adapters/antigravity/plugin.json",
                ),
                evidence=Evidence(
                    kind="runtime",
                    ref="agy plugin validate (rules 1) + live `<user_rules>` load",
                    date="2026-12-10",
                ),
                note=(
                    "generated Antigravity plugin emits rules/AGENTS.md from "
                    "shared harness instructions and compaction contract; agy "
                    "plugin validate reports rules 1 and live sessions load it "
                    "into `<user_rules>`"
                ),
                probe=_exists(".agents/harness/adapters/antigravity/rules/AGENTS.md"),
            ),
            "crush": Cell(
                parity="aligned",
                mode="native",
                artifacts=("~/.config/crush/shared-harness.md",),
                evidence=Evidence(
                    kind="probe", ref="file_exists", date=_PROBED_2026_08_29
                ),
                note=(
                    "inlined shared harness instructions + compaction contract; "
                    "loaded through option global-context-path in the generated "
                    "crushrc"
                ),
                probe=_exists(".config/crush/shared-harness.md"),
            ),
        },
    ),
    Capability(
        id="instructions.project_file",
        domain="instructions",
        title="Repository instructions file",
        priority="p0",
        contract=(
            "A repository's own agent instructions file is discovered by every "
            "harness, and we record which filename each one reads."
        ),
    ),
    Capability(
        id="instructions.precedence",
        domain="instructions",
        title="Instruction precedence order",
        priority="p1",
        contract=(
            "When global, project, and directory-scoped instructions all apply, "
            "the resolution order is known per harness."
        ),
    ),
    Capability(
        id="skills.shared",
        domain="skills",
        title="Shared skill discovery",
        priority="p0",
        contract="Shared skills load from ~/.agents/skills.",
        canonical=("~/.agents/skills",),
        verify="python3 scripts/agent-harnesses.py inventory --json",
        cells={
            "claude": Cell(
                parity="partial",
                mode="adapter",
                artifacts=(
                    "~/.claude/skills/test-driven-development/SKILL.md",
                    _SHARED,
                ),
                evidence=Evidence(kind="local", ref="static adapter coverage only"),
                next_action=(
                    "Run the real Claude session and confirm /skills lists the "
                    "generated pointers, then return the cell to aligned with "
                    "that observation"
                ),
                probe=_exists(".claude/skills/test-driven-development/SKILL.md"),
            ),
            "codex": Cell(
                parity="aligned",
                mode="shared",
                artifacts=(_SHARED,),
                evidence=Evidence(
                    kind="probe", ref="file_exists", date=_PROBED_2026_08_29
                ),
                probe=_exists(".agents/skills/test-driven-development/SKILL.md"),
            ),
            "opencode": Cell(
                parity="aligned",
                mode="shared",
                artifacts=(_SHARED,),
                evidence=Evidence(
                    kind="probe", ref="file_exists", date=_PROBED_2026_08_29
                ),
                probe=_exists(".agents/skills/test-driven-development/SKILL.md"),
            ),
            "pi": Cell(
                parity="aligned",
                mode="shared",
                artifacts=(_SHARED,),
                evidence=Evidence(
                    kind="probe", ref="file_exists", date=_PROBED_2026_08_29
                ),
                probe=_exists(".agents/skills/test-driven-development/SKILL.md"),
            ),
            "omp": Cell(
                parity="aligned",
                mode="native",
                artifacts=("~/.agents/skills",),
                evidence=Evidence(
                    kind="probe", ref="file_exists", date=_PROBED_2026_08_29
                ),
                probe=_exists(".agents/skills/test-driven-development/SKILL.md"),
            ),
            "antigravity": Cell(
                parity="aligned",
                mode="native",
                artifacts=("~/.agents/skills",),
                evidence=Evidence(
                    kind="docs",
                    ref="https://antigravity.google/docs/skills.md",
                    date="2026-12-07",
                ),
                probe=_exists(".agents/skills/test-driven-development/SKILL.md"),
                note=(
                    "Antigravity discovers .agents/skills natively (workspace and ~/.agents/skills)"
                ),
            ),
            "crush": Cell(
                parity="aligned",
                mode="native",
                artifacts=("~/.agents/skills",),
                evidence=Evidence(
                    kind="probe",
                    ref="file_exists",
                    version="crush version v0.105.0",
                    date="2026-12-08",
                ),
                probe=_exists(".agents/skills/test-driven-development/SKILL.md"),
                note=(
                    "Crush v0.105.0 and later (verified through v1.0.0; internal/config/load.go) already include "
                    "~/.agents/skills and ~/.claude/skills in its default global "
                    "skill roots alongside ~/.config/crush/skills and "
                    "~/.config/agents/skills; generated crushrc sets option "
                    "global-skill-path to ~/.agents/skills, replacing those "
                    "default roots so discovery stays explicit and single-rooted"
                ),
            ),
        },
    ),
    Capability(
        id="skills.discovery_roots",
        domain="skills",
        title="Skill discovery roots",
        priority="p0",
        contract=(
            "Every harness reaches ~/.agents/skills natively or through a "
            "generated pointer, with no hand-copied skill bodies."
        ),
        canonical=("~/.agents/skills",),
    ),
    Capability(
        id="skills.identity",
        domain="skills",
        title="Skill identity and trigger",
        priority="p0",
        contract=(
            "A shared skill's name and trigger description are expressed in the "
            "harness's own skill metadata without forking the shared SKILL.md."
        ),
        porting="Keep `SKILL.md` to standard `name` and `description` first.",
        note="Most portable part of a skill.",
        cells={
            "claude": Cell(
                parity="unknown", surface="`name`, `description` in `SKILL.md`"
            ),
            "codex": Cell(
                parity="unknown", surface="`name`, `description` in `SKILL.md`"
            ),
            "opencode": Cell(
                parity="unknown", surface="`name`, `description` in `SKILL.md`"
            ),
            "pi": Cell(parity="unknown", surface="Local `skills` path adapter"),
            "omp": Cell(parity="unknown", surface="Shared skills path"),
            "antigravity": Cell(
                parity="unknown", surface="`name`, `description` in `SKILL.md`"
            ),
            "crush": Cell(
                parity="unknown", surface="`name`, `description` in `SKILL.md`"
            ),
        },
    ),
    Capability(
        id="skills.manual_only",
        domain="skills",
        title="Manual-only procedural skills",
        priority="p1",
        contract=(
            "A procedural skill the user runs deliberately is not model-invoked, "
            "expressed through whatever key that harness documents."
        ),
        porting=(
            "Represent intent per harness; do not copy one vendor key everywhere."
        ),
        note=(
            "Codex 0.162.1: `allow_implicit_invocation: false` removes the skill "
            "from the model-visible skill list; the user can still run it as "
            "`$<name>`."
        ),
        cells={
            "claude": Cell(
                parity="unknown", surface="`disable-model-invocation: true`"
            ),
            "codex": Cell(
                parity="unknown",
                surface=(
                    "`agents/openai.yaml` `policy.allow_implicit_invocation: false`"
                ),
            ),
            "opencode": Cell(
                parity="absent",
                surface="No per-skill invocation-policy field",
                evidence=Evidence(
                    kind="docs",
                    ref="https://opencode.ai/docs/permissions/",
                    version="1.18.25",
                    date="2026-09-02",
                ),
                note=(
                    "Permissions are keyed by tool (bash/edit/skill/...) and match "
                    "input patterns, not an invocation-policy flag; `skill` "
                    "permission can only allow/ask/deny loading a named skill "
                    "outright, it cannot distinguish implicit model-triggered "
                    "invocation from explicit user invocation. To keep a rarely "
                    "used procedural skill out of context entirely, move it out "
                    "of scanned skill paths or gate it behind `[[skills.config]] "
                    "enabled = false`-style per-project config; there is no "
                    "Codex-equivalent policy toggle to port."
                ),
            ),
            "pi": Cell(parity="unknown", surface="Local adapter or command wrapper"),
            "omp": Cell(parity="unknown", surface="Local adapter or command wrapper"),
            "antigravity": Cell(
                parity="absent",
                mode="none",
                surface="No per-skill invocation policy field",
                evidence=Evidence(
                    kind="docs",
                    ref="https://antigravity.google/docs/skills.md",
                    date="2026-12-07",
                ),
                note="Native .agents/skills discovery loads all skills; no per-skill allow_implicit_invocation equivalent.",
            ),
            "crush": Cell(parity="unknown", surface="`disable-model-invocation: true`"),
        },
    ),
    Capability(
        id="skills.path_scope",
        domain="skills",
        title="File/path-scoped guidance",
        priority="p2",
        contract=(
            "Guidance that only applies to certain paths is scoped by the "
            "harness's own mechanism rather than loaded unconditionally."
        ),
        porting="Use only where the target harness documents path scoping.",
        note="Not part of the shared Agent Skills core.",
        cells={
            "claude": Cell(parity="unknown", surface="`paths` frontmatter"),
            "codex": Cell(
                parity="unknown",
                surface="Prefer nested repo skills or concise descriptions",
            ),
            "opencode": Cell(
                parity="unknown", surface="Directory discovery plus permissions"
            ),
            "pi": Cell(parity="unknown", surface="Local adapter only"),
            "omp": Cell(parity="unknown", surface="Local adapter only"),
            "antigravity": Cell(parity="unknown", surface="Local adapter only"),
            "crush": Cell(
                parity="unknown",
                surface="No documented equivalent; scope through the description",
            ),
        },
    ),
    Capability(
        id="skills.tool_preapproval",
        domain="skills",
        title="Skill-level tool preapproval",
        priority="p1",
        contract=(
            "Where a skill needs specific tools preapproved, that is expressed "
            "in the harness's own permission surface, never assumed portable."
        ),
        porting="Treat `allowed-tools` as nonportable and client-specific.",
        note="The Agent Skills spec marks `allowed-tools` experimental.",
        cells={
            "claude": Cell(
                parity="unknown", surface="`allowed-tools` and `disallowed-tools`"
            ),
            "codex": Cell(
                parity="unknown",
                surface=(
                    "Use permissions, hooks, or dependency metadata; no "
                    "skill-level allowlist"
                ),
            ),
            "opencode": Cell(
                parity="unknown",
                surface=(
                    "`permission.skill` controls skill loading, not tool preapproval"
                ),
            ),
            "pi": Cell(parity="unknown", surface="Extension or settings adapter"),
            "omp": Cell(parity="unknown", surface="config.yml tools.approval"),
            "antigravity": Cell(parity="unknown", surface="Hook/adapter guard"),
            "crush": Cell(
                parity="unknown",
                surface=(
                    "`permissions allow`/`deny` in crushrc; no skill-level allowlist"
                ),
            ),
        },
    ),
    Capability(
        id="skills.ui_metadata",
        domain="skills",
        title="Skill UI metadata",
        priority="p2",
        contract=(
            "Presentation metadata for a shared skill lives in a harness-specific "
            "sidecar so the portable SKILL.md stays vendor-neutral."
        ),
        porting="Keep presentation metadata in harness-specific sidecars.",
        note="Do not put Codex `interface` fields in portable `SKILL.md`.",
        cells={
            "claude": Cell(
                parity="unknown",
                surface="Skill frontmatter or marketplace/plugin metadata",
            ),
            "codex": Cell(
                parity="unknown", surface="`agents/openai.yaml` `interface` fields"
            ),
            "opencode": Cell(
                parity="unknown", surface="`metadata` map only; unknown fields ignored"
            ),
            "pi": Cell(parity="unknown", surface="Local settings/extension only"),
            "omp": Cell(parity="unknown", surface="Local config only"),
            "antigravity": Cell(
                parity="unknown", surface="Plugin manifest or adapter metadata"
            ),
            "crush": Cell(
                parity="unknown", surface="`metadata` map plus `user-invocable`"
            ),
        },
    ),
    Capability(
        id="commands.active",
        domain="commands",
        title="Active shared commands",
        priority="p0",
        contract=(
            "The active commands are available through generated native prompts."
        ),
        canonical=("~/.agents/harness/commands",),
        verify="python3 scripts/agent-harnesses.py inventory --json",
        cells={
            "claude": Cell(
                parity="aligned",
                mode="native",
                artifacts=("~/.claude/commands",),
                evidence=_LOCAL_2026_06_27,
                probe=_exists(".claude/commands/2ndbrain.md"),
                note="source commands",
            ),
            "codex": Cell(
                parity="divergent",
                mode="shared",
                surface="`$skill` via `~/.agents/skills` (custom prompts removed in 0.117.0)",
                artifacts=("~/.agents/skills",),
                evidence=Evidence(
                    kind="source",
                    ref="https://github.com/openai/codex/pull/16115",
                    version="codex-cli 0.174.0",
                    date="2026-12-10",
                ),
                note=(
                    "Codex deprecated and removed ~/.codex/prompts custom slash "
                    "commands in codex-cli 0.117.0 (openai/codex#15941, #16115); "
                    "shared workflows are invoked as `$skill`."
                ),
                divergence="codex-commands-replaced-by-skills",
            ),
            "opencode": Cell(
                parity="aligned",
                mode="adapter",
                artifacts=("~/.config/opencode/commands",),
                evidence=Evidence(
                    kind="probe", ref="file_exists", date=_PROBED_2026_08_29
                ),
                probe=_exists(".config/opencode/commands/2ndbrain.md"),
                note="generated command templates",
            ),
            "pi": Cell(
                parity="aligned",
                mode="adapter",
                artifacts=("~/.pi/agent/prompts",),
                evidence=Evidence(
                    kind="probe", ref="file_exists", date=_PROBED_2026_08_29
                ),
                probe=_exists(".pi/agent/prompts/2ndbrain.md"),
                note="generated prompt templates",
            ),
            "omp": Cell(
                parity="aligned",
                mode="native",
                artifacts=("~/.claude/commands",),
                evidence=_LOCAL_2026_06_27,
                probe=_exists(".claude/commands/2ndbrain.md"),
            ),
            "antigravity": Cell(
                parity="absent",
                surface="Plugins load skills, agents, rules, hooks, mcpServers",
                evidence=Evidence(
                    kind="docs",
                    ref="agy plugin hooks/spec (embedded docs)",
                    version="1.3.3",
                    date=_PROBED_2026_10_16,
                ),
                note=(
                    "agy 1.3.3 plugins load skills, agents, rules, hooks, "
                    "mcpServers and sidecars only; command wrappers are not "
                    "generated because flattening them into skills would make "
                    "user-run workflows implicitly invocable"
                ),
            ),
            "crush": Cell(
                parity="divergent",
                mode="native",
                artifacts=("~/.agents/skills",),
                evidence=Evidence(
                    kind="local",
                    ref="docs/decisions/2026-12-10-clear-harness-parity-audit-open-items.md",
                    version="crush version v0.105.0",
                    date="2026-12-10",
                ),
                note=(
                    "crush has no user-defined slash-command surface; Crush "
                    "harness support is queued for removal rather than forking "
                    "shared SKILL.md frontmatter"
                ),
                divergence="crush-no-custom-commands",
            ),
        },
    ),
    Capability(
        id="commands.user_defined",
        domain="commands",
        title="User-defined command surface",
        priority="p1",
        contract=(
            "The shared command prompts are invocable by name in the "
            "harness's own command surface."
        ),
        canonical=("~/.agents/harness/commands",),
    ),
    Capability(
        id="commands.arguments",
        domain="commands",
        title="Command argument substitution",
        priority="p2",
        contract=(
            "A shared command can receive arguments through the harness's own "
            "substitution syntax."
        ),
    ),
    Capability(
        id="agents.specialists",
        domain="agents",
        title="Specialist agents for delegation",
        priority="p0",
        contract="Specialist agents are represented for delegation.",
        canonical=("~/.agents/harness/agents",),
        verify="python3 scripts/agent-harnesses.py inventory --json",
        cells={
            "claude": Cell(
                parity="aligned",
                mode="native",
                artifacts=("~/.claude/agents",),
                evidence=Evidence(
                    kind="probe", ref="file_exists", date=_PROBED_2026_08_29
                ),
                probe=_exists(".claude/agents/cli-expert.md"),
                note="native Claude agents include these plus additional specialists",
            ),
            "codex": Cell(
                parity="aligned",
                mode="native",
                artifacts=("~/.codex/agents",),
                evidence=_LOCAL_2026_06_27,
                probe=_exists(".codex/agents/cli-expert.toml"),
                note="native Codex TOML agents",
            ),
            "opencode": Cell(
                parity="aligned",
                mode="adapter",
                artifacts=("~/.config/opencode/agents",),
                evidence=Evidence(
                    kind="probe", ref="file_exists", date=_PROBED_2026_08_29
                ),
                probe=_exists(".config/opencode/agents/cli-expert.md"),
                note="generated agent config",
            ),
            "pi": Cell(
                parity="absent",
                surface="No agent registry or subagent support in Pi 1.2.0",
                evidence=Evidence(
                    kind="docs",
                    ref="pi CLI config reference",
                    version="1.2.0",
                    date=_PROBED_2026_10_16,
                ),
                note=(
                    "Pi 1.2.0 has no agent registry or subagent support; no "
                    "adapter is generated"
                ),
            ),
            "omp": Cell(
                parity="aligned",
                mode="native",
                artifacts=("~/.omp/agent/agents",),
                evidence=Evidence(
                    kind="probe", ref="file_exists", date=_PROBED_2026_08_29
                ),
                probe=_exists(".omp/agent/agents/cli-expert.md"),
                note="generated from shared specialist definitions",
            ),
            "antigravity": Cell(
                parity="aligned",
                mode="adapter",
                surface="~/.agents/harness/adapters/antigravity/agents/*.md",
                artifacts=("~/.agents/harness/adapters/antigravity/agents",),
                evidence=Evidence(
                    kind="runtime",
                    ref="live cli-expert isolated subagent delegation probe",
                    version="1.5.25",
                    date="2026-12-10",
                ),
                probe=_exists(
                    ".agents/harness/adapters/antigravity/agents/cli-expert.md"
                ),
                note=(
                    "generated Antigravity agent wrappers load and delegate in "
                    "isolated subagent contexts (verified live via `cli-expert`)"
                ),
            ),
            "crush": Cell(
                parity="divergent",
                mode="native",
                artifacts=("~/.agents/harness/agents",),
                evidence=Evidence(
                    kind="local",
                    ref="docs/decisions/2026-12-10-clear-harness-parity-audit-open-items.md",
                    version="crush version v0.105.0",
                    date="2026-12-10",
                ),
                note=(
                    "crush ships only built-in agents (coder, task) with no "
                    "user-defined agent surface (charmbracelet/crush#3269); "
                    "Crush harness support is queued for removal"
                ),
                divergence="crush-no-custom-agents",
            ),
        },
    ),
    Capability(
        id="agents.tool_restrictions",
        domain="agents",
        title="Subagent tool restrictions",
        priority="p1",
        contract=(
            "A delegated specialist runs with the tool set its definition allows, "
            "enforced by the harness or by the shared guard."
        ),
        porting=(
            "Prefer native agent configuration; use shared hooks for "
            "cross-harness safety."
        ),
        note="Shared harness guard covers only normalized shell/write/edit safety.",
        cells={
            "claude": Cell(
                parity="unknown",
                surface="Agent `tools`, `disallowedTools`, `permissionMode`",
            ),
            "codex": Cell(
                parity="unknown",
                surface="Agent TOML permissions/sandbox and inherited MCP config",
            ),
            "opencode": Cell(
                parity="unknown", surface="Agent `permission` and `tools`"
            ),
            "pi": Cell(parity="unknown", surface="Extension-enforced guard"),
            "omp": Cell(
                parity="unknown",
                surface="Generated agent wrappers in ~/.omp/agent/agents",
            ),
            "antigravity": Cell(
                parity="unknown", surface="Generated hook/guard adapter"
            ),
            "crush": Cell(
                parity="unknown",
                surface=(
                    "`permissions deny` hides tools; PreToolUse hook for the rest"
                ),
            ),
        },
    ),
    Capability(
        id="agents.user_defined",
        domain="agents",
        title="User-defined agent registration",
        priority="p1",
        contract=(
            "The shared specialist agents are registerable as named agents the "
            "harness can select."
        ),
        canonical=("~/.agents/harness/agents",),
    ),
    Capability(
        id="agents.delegation_isolation",
        domain="agents",
        title="Delegated context isolation",
        priority="p1",
        contract=(
            "A delegated subagent runs in its own context window and returns a "
            "summary rather than inlining into the parent transcript."
        ),
        cells={
            "crush": Cell(
                parity="absent",
                mode="native",
                surface="crushrc `option subagents false`; `permissions deny agent agent_dispatch lsp_rename`",
                artifacts=("~/.config/crush/crushrc",),
                evidence=Evidence(
                    kind="probe",
                    ref="file_contains",
                    version="crush version v0.105.0",
                    date="2026-12-10",
                ),
                note=(
                    "subagents are disabled on purpose: Crush PreToolUse runs on "
                    "top-level tool calls only, so subagent tool calls would "
                    "bypass the shared guard; option/permission syntax is as "
                    "generated, not verified against Crush docs"
                ),
                next_action=(
                    "Re-enable once Crush intercepts subagent and multi-file LSP edits"
                ),
                probe=_contains(".config/crush/crushrc", r"option subagents false"),
            ),
        },
    ),
    Capability(
        id="hooks.safety",
        domain="hooks",
        title="Shared safety guard",
        priority="p0",
        contract=(
            "Dangerous commands, protected writes, and secret-like content are "
            "blocked consistently."
        ),
        canonical=(_SAFETY,),
        verify="bats tests/ness-shims.bats",
        cells={
            "claude": Cell(
                parity="aligned",
                mode="adapter",
                artifacts=(_SAFETY,),
                evidence=Evidence(
                    kind="probe", ref="file_contains", date=_PROBED_2026_08_29
                ),
                probe=_contains(".claude/settings.json", r"bash-guard\.sh"),
            ),
            "codex": Cell(
                parity="aligned",
                mode="adapter",
                artifacts=(_SAFETY,),
                evidence=Evidence(
                    kind="probe", ref="file_contains", date=_PROBED_2026_08_29
                ),
                probe=_contains(".codex/hooks.json", r"bash-guard\.sh"),
            ),
            "opencode": Cell(
                parity="partial",
                mode="adapter",
                artifacts=(_SAFETY,),
                evidence=Evidence(
                    kind="probe",
                    ref="cli_output_contains",
                    date="2026-12-08",
                ),
                probe={
                    "kind": "cli_output_contains",
                    "cmd": "opencode",
                    "args": "plugin list",
                    "pattern": r"\bshared-harness-guard\b",
                },
                note=(
                    "V2 {id, setup} plugin in ~/.config/opencode/plugins/harness.ts "
                    "verified loaded via opencode plugin list; the V2 hook names "
                    "(ctx.tool.hook execute.before, ctx.session.hook compaction) "
                    "and config keys were seen only as strings in the opencode 2.4.1 "
                    "binary and are not runtime-verified, so a wrong hook name "
                    "would load but never fire; guard `prompt` verdicts block"
                ),
                next_action=(
                    "Runtime-verify that the V2 execute.before hook fires and "
                    "blocks in opencode"
                ),
            ),
            "pi": Cell(
                parity="aligned",
                mode="adapter",
                artifacts=(_SAFETY,),
                evidence=Evidence(
                    kind="probe", ref="file_contains", date=_PROBED_2026_08_29
                ),
                probe=_contains(".pi/agent/extensions/harness.ts", r"\bness\b"),
            ),
            "omp": Cell(
                parity="partial",
                mode="adapter",
                artifacts=(
                    "~/.omp/agent/hooks/pre/harness-guard.ts",
                    "~/.omp/agent/config.yml",
                ),
                evidence=Evidence(
                    kind="probe", ref="file_contains", date=_PROBED_2026_11_08
                ),
                note=(
                    "the ness pre-tool hook is disabled on purpose: disabledExtensions "
                    "lists hook:pre:harness-guard:harness-guard.ts in "
                    "~/.omp/agent/config.yml (b47ea03); OMP "
                    "runs approvalMode yolo with sudo denied and gitGuard on"
                ),
                next_action=(
                    "Remove hook:pre:harness-guard:harness-guard.ts from "
                    "disabledExtensions in ~/.omp/agent/config.yml and the profile "
                    "configs when ness should gate OMP again, and return this cell "
                    "to aligned in the same change, since the probe passes only "
                    "while the entry is present"
                ),
                probe=_contains(
                    ".omp/agent/config.yml",
                    r"(?m)^\s*-\s*hook:pre:harness-guard:harness-guard\.ts",
                ),
            ),
            "antigravity": Cell(
                parity="aligned",
                mode="adapter",
                surface="hooks.json PreToolUse -> harness-guard.sh -> ness",
                artifacts=(
                    "~/.agents/harness/adapters/antigravity/hooks.json",
                    "~/.agents/harness/adapters/antigravity/scripts/harness-guard.sh",
                ),
                evidence=Evidence(
                    kind="runtime",
                    ref="live PreToolUse ness hook denies observed in session",
                    version="1.5.25",
                    date="2026-12-10",
                ),
                note=(
                    "generated Antigravity PreToolUse hook shim execs "
                    "`~/.local/bin/ness` and blocks denied shell and "
                    "control-plane calls live"
                ),
                probe=_contains(
                    ".agents/harness/adapters/antigravity/hooks.json",
                    r"harness-guard\.sh",
                ),
            ),
            "crush": Cell(
                parity="divergent",
                mode="adapter",
                artifacts=(
                    "~/.config/crush/crushrc",
                    "~/.config/crush/hooks/harness-guard.sh",
                ),
                evidence=Evidence(kind="probe", ref="file_contains", date="2026-12-10"),
                note=(
                    "generated crush PreToolUse shim execs `ness` and passes "
                    "`tests/ness-shims.bats`, but no crush provider is "
                    "configured because Crush harness support is queued for "
                    "removal"
                ),
                probe=_contains(".config/crush/crushrc", r"harness-guard\.sh"),
                divergence="crush-guard-unconfigured-retiring",
            ),
        },
    ),
    Capability(
        id="hooks.events",
        domain="hooks",
        title="Pre-tool-use event",
        priority="p0",
        contract=(
            "The harness exposes a pre-tool-use event that fires before shell, "
            "write, and edit calls."
        ),
    ),
    Capability(
        id="hooks.payload_shape",
        domain="hooks",
        title="Normalized hook payload",
        priority="p0",
        contract=(
            "The harness's hook payload normalizes to "
            "~/.agents/harness/hooks/contract.json without losing tool name, "
            "command, path, content, or cwd."
        ),
        canonical=("~/.agents/harness/hooks/contract.json",),
    ),
    Capability(
        id="hooks.block_protocol",
        domain="hooks",
        title="Hook veto protocol",
        priority="p0",
        contract=(
            "A hook can veto a tool call, and the harness surfaces the shared "
            "guard's reason string to the user."
        ),
    ),
    Capability(
        id="permissions.rules",
        domain="permissions",
        title="Native permission rules",
        priority="p1",
        contract=(
            "Native allow/deny rules are expressed only where they add to, never "
            "weaken, the shared guard decision."
        ),
        canonical=(_SAFETY, "~/scripts/harness_policy.py"),
        verify="just harness-check",
        cells={
            "claude": Cell(
                parity="aligned",
                mode="adapter",
                artifacts=("~/.claude/settings.json",),
                evidence=Evidence(kind="local", ref="just harness-check"),
            ),
            "opencode": Cell(
                parity="aligned",
                mode="adapter",
                artifacts=("~/.config/opencode/opencode.jsonc",),
                evidence=Evidence(kind="local", ref="just harness-check"),
            ),
            "antigravity": Cell(
                parity="aligned",
                mode="adapter",
                artifacts=("~/.gemini/antigravity-cli/settings.json",),
                evidence=Evidence(kind="local", ref="just harness-check"),
            ),
            "omp": Cell(
                parity="aligned",
                mode="adapter",
                surface=(
                    "tools.approvalMode + bash.patterns via just harness-perms-apply"
                ),
                evidence=Evidence(kind="local", ref="just harness-perms-apply"),
            ),
            "codex": Cell(
                parity="partial",
                mode="native",
                surface="`prefix_rule` entries in ~/.codex/rules/*.rules; sandbox_mode enum",
                artifacts=("~/.codex/rules/default.rules",),
                evidence=Evidence(
                    kind="local",
                    ref="~/.codex/rules/default.rules",
                    version="codex-cli 0.174.0",
                    date="2026-12-08",
                ),
                note=(
                    "Hand-maintained prefix_rule entries exist in "
                    "~/.codex/rules/default.rules; not generated from harness_policy.py"
                ),
                next_action=(
                    "Decide whether to render ~/.codex/rules/*.rules from "
                    "harness_policy.py or record native hand-maintenance as aligned"
                ),
            ),
            "pi": Cell(
                parity="absent",
                surface=(
                    "No native permission-rule surface; the shared guard runs via "
                    "~/.pi/agent/extensions/harness.ts"
                ),
                evidence=Evidence(kind="docs", ref="pi CLI config reference"),
            ),
            "crush": Cell(
                parity="divergent",
                mode="native",
                surface=(
                    "crushrc `permissions allow|deny|safe|block|unblock`, none "
                    "configured; shared guard runs via "
                    "~/.config/crush/hooks/harness-guard.sh"
                ),
                evidence=Evidence(
                    kind="docs",
                    ref="https://github.com/charmbracelet/crush/blob/v0.105.0/docs/configuration/03-permissions.md",
                    version="crush version v0.105.0",
                    date="2026-12-10",
                ),
                note=(
                    "hook-only enforcement via `harness-guard.sh` is retained "
                    "until Crush harness support is removed"
                ),
                divergence="crush-permissions-retiring",
            ),
        },
    ),
    Capability(
        id="permissions.sandbox",
        domain="permissions",
        title="OS-level sandboxing",
        priority="p2",
        contract=(
            "Whether the harness can run tools inside an OS-level sandbox, and "
            "how that interacts with the shared guard."
        ),
    ),
    Capability(
        id="permissions.approval_modes",
        domain="permissions",
        title="Interactive approval modes",
        priority="p1",
        contract=(
            "The harness's interactive approval modes are known, and the default "
            "mode does not bypass the guard."
        ),
        canonical=(_SAFETY, "~/scripts/harness_policy.py"),
        verify="just harness-check",
        cells={
            "claude": Cell(
                parity="aligned",
                mode="adapter",
                surface="`permissions.defaultMode`",
                artifacts=("~/.claude/settings.json",),
                evidence=Evidence(kind="local", ref="just harness-check"),
                note="Resolved default: auto",
            ),
            "omp": Cell(
                parity="aligned",
                mode="adapter",
                surface="`tools.approvalMode`",
                evidence=Evidence(kind="local", ref="just harness-perms-apply"),
                note="Resolved default: yolo",
            ),
            "opencode": Cell(
                parity="aligned",
                mode="adapter",
                surface="`permission.edit`",
                artifacts=("~/.config/opencode/opencode.jsonc",),
                evidence=Evidence(kind="local", ref="just harness-check"),
                note="Resolved default: ask",
            ),
            "antigravity": Cell(
                parity="aligned",
                mode="native",
                surface="`toolPermission`",
                evidence=Evidence(
                    kind="local", ref="~/.gemini/antigravity-cli/settings.json"
                ),
                note="Resolved default: always-proceed (TURBO / sandbox off by user choice)",
            ),
            "codex": Cell(
                parity="aligned",
                mode="native",
                surface="`sandbox_mode`",
                evidence=Evidence(kind="local", ref="~/.codex/config.toml"),
                note="Resolved default: workspace-write",
            ),
            "pi": Cell(
                parity="aligned",
                mode="native",
                surface="`defaultProjectTrust`",
                artifacts=("~/.pi/agent/settings.json",),
                evidence=Evidence(kind="local", ref="just harness-check"),
                note="Resolved default: ask",
            ),
            "crush": Cell(
                parity="aligned",
                mode="native",
                surface=(
                    "CLI `-y`/`--yolo`, `-yy` (`sysadmin`), `--normal`; "
                    "crushrc `option default-mode`"
                ),
                evidence=Evidence(
                    kind="docs",
                    ref="https://github.com/charmbracelet/crush/blob/v0.105.0/docs/configuration/03-permissions.md",
                    version="crush version v0.105.0",
                    date="2026-12-08",
                ),
                note=(
                    "Resolved default: normal (interactive prompts; crushrc "
                    "sets option default-mode normal explicitly)"
                ),
            ),
        },
    ),
    Capability(
        id="mcp.dependencies",
        domain="mcp",
        title="MCP/tool dependencies",
        priority="p1",
        contract=(
            "A skill or agent that needs an MCP server declares it where the "
            "harness can act on the declaration."
        ),
        canonical=("~/scripts/harness_policy.py",),
        verify="just harness-check",
        porting=(
            "Declare dependencies near the harness that can enforce or install them."
        ),
        note="Dependency metadata is advisory unless the harness enforces it.",
        cells={
            "claude": Cell(
                parity="aligned",
                mode="adapter",
                surface="`.mcp.json`, settings, or agent `mcpServers`",
                artifacts=("~/.mcp.json",),
                evidence=Evidence(kind="local", ref="just harness-check"),
            ),
            "codex": Cell(
                parity="aligned",
                mode="native",
                surface=(
                    "`agents/openai.yaml` `dependencies.tools` plus `config.toml` MCP"
                ),
                artifacts=("~/.codex/config.toml",),
                evidence=Evidence(
                    kind="local",
                    ref="commit 5574124 + ~/.codex/config.toml [mcp_servers.*]",
                    version="codex-cli 0.174.0",
                    date="2026-12-10",
                ),
                note=(
                    "`~/.codex/config.toml` declares `[mcp_servers.*]` natively "
                    "(`openaiDeveloperDocs`); `[mcp_servers.filesystem]` was "
                    "intentionally dropped in commit 5574124 because its write "
                    "tools bypassed `hooks.json` and `sandbox_mode`"
                ),
            ),
            "opencode": Cell(
                parity="aligned",
                mode="adapter",
                surface="`mcp` config",
                artifacts=("~/.config/opencode/opencode.jsonc",),
                evidence=Evidence(kind="local", ref="just harness-check"),
            ),
            "pi": Cell(
                parity="aligned",
                mode="native",
                surface=(
                    "Built-in MCP (`~/.pi/agent/mcp.json`, managed via "
                    "`pi mcp add|remove|list`), none configured"
                ),
                evidence=Evidence(
                    kind="runtime",
                    ref="pi mcp --help + commit 5574124",
                    version="1.8.0",
                    date="2026-12-10",
                ),
                note=(
                    "no generated harness MCP config deploys the `$HOME`-wide "
                    "`filesystem` server after commit 5574124 (the stale "
                    '`MCP_SERVERS["filesystem"]` entry in `harness_policy.py` '
                    "awaits human control-plane cleanup); `~/.pi/agent/mcp.json` "
                    "is omitted until a server is needed"
                ),
            ),
            "omp": Cell(
                parity="aligned",
                mode="adapter",
                surface="~/.omp/agent/mcp.json",
                artifacts=("~/.omp/agent/mcp.json",),
                evidence=Evidence(kind="local", ref="just harness-check"),
            ),
            "antigravity": Cell(
                parity="aligned",
                mode="adapter",
                surface="Generated `mcp_config.json`",
                artifacts=("~/.agents/harness/adapters/antigravity/mcp_config.json",),
                evidence=Evidence(kind="local", ref="just harness-check"),
            ),
            "crush": Cell(
                parity="aligned",
                mode="native",
                surface=(
                    "crushrc `mcp add <name> --type stdio|sse|http` and "
                    "`mcp remove <name>` (no CLI `crush mcp` subcommand; "
                    "~/.config/crush/crush.json remains protected)"
                ),
                evidence=Evidence(
                    kind="docs",
                    ref="https://github.com/charmbracelet/crush/blob/v0.105.0/docs/integrations/01-mcps.md",
                    version="crush version v0.105.0",
                    date="2026-12-10",
                ),
                note=(
                    "no generated harness MCP config deploys `filesystem` after "
                    'commit 5574124 (the stale `MCP_SERVERS["filesystem"]` '
                    "entry in `harness_policy.py` awaits human control-plane "
                    "cleanup), and Crush harness support is queued for removal"
                ),
            ),
        },
    ),
    Capability(
        id="mcp.transport",
        domain="mcp",
        title="MCP transport and config file",
        priority="p1",
        contract=(
            "MCP servers are declared once per harness with a known transport and "
            "a known config file."
        ),
    ),
    Capability(
        id="mcp.credential_scope",
        domain="mcp",
        title="MCP credential scope",
        priority="p0",
        contract=(
            "MCP credentials come from the environment and are never written into "
            "a tracked harness config file."
        ),
    ),
    Capability(
        id="models.effort",
        domain="models",
        title="Model and effort overrides",
        priority="p1",
        contract=(
            "A shared skill or agent's model and reasoning-effort intent maps to "
            "each harness's own model configuration."
        ),
        porting="Map separately for skills, agents, and global config.",
        note="Never assume model aliases mean the same provider/model.",
        cells={
            "claude": Cell(parity="unknown", surface="Skill/agent `model`, `effort`"),
            "codex": Cell(
                parity="unknown",
                surface="Agent TOML `model`, `model_reasoning_effort`",
            ),
            "opencode": Cell(
                parity="unknown", surface="Global or agent `model`; `small_model`"
            ),
            "pi": Cell(
                parity="unknown", surface="`defaultModel`, `defaultThinkingLevel`"
            ),
            "omp": Cell(parity="unknown", surface="modelRoles, defaultThinkingLevel"),
            "antigravity": Cell(parity="unknown", surface="Not verified in adapter"),
            "crush": Cell(
                parity="unknown",
                surface="`model large`/`model small` with `--reasoning-effort`",
            ),
        },
    ),
    Capability(
        id="models.provider_config",
        domain="models",
        title="Provider and endpoint resolution",
        priority="p1",
        contract=(
            "Which provider and endpoint a model alias resolves to is explicit "
            "in that harness's config, not an undocumented default."
        ),
    ),
    Capability(
        id="models.selection",
        domain="models",
        title="Default model and overrides",
        priority="p1",
        contract=(
            "The default model and the per-session override mechanism are known "
            "per harness."
        ),
    ),
    Capability(
        id="models.small_model",
        domain="models",
        title="Cheap/fast model role",
        priority="p2",
        contract=(
            "Whether the harness has a separate cheap/fast model role, and what "
            "it is used for."
        ),
    ),
    Capability(
        id="sessions.compaction",
        domain="sessions",
        title="Compaction preservation",
        priority="p1",
        contract=(
            "Compaction preserves modified files, branch, pending work, and test state."
        ),
        canonical=("~/.agents/harness/hooks/contract.json",),
        verify="python3 scripts/agent-harnesses.py verify",
        cells={
            "claude": Cell(
                parity="aligned",
                mode="native",
                artifacts=("~/.claude/settings.json",),
                evidence=Evidence(
                    kind="probe", ref="file_exists", date=_PROBED_2026_08_29
                ),
                probe=_exists(".claude/settings.json"),
                note="native PreCompact hook",
            ),
            "codex": Cell(
                parity="aligned",
                mode="native",
                artifacts=("~/.codex/AGENTS.md",),
                evidence=Evidence(
                    kind="probe", ref="file_exists", date=_PROBED_2026_08_29
                ),
                probe=_exists(".codex/AGENTS.md"),
                note=(
                    "Compact Preservation section in ~/.codex/AGENTS.md; the "
                    "PreCompact hook was removed"
                ),
            ),
            "opencode": Cell(
                parity="aligned",
                mode="adapter",
                artifacts=("~/.config/opencode/plugins/harness.ts",),
                evidence=Evidence(
                    kind="probe",
                    ref="file_contains",
                    date="2026-12-08",
                ),
                probe=_contains(
                    ".config/opencode/plugins/harness.ts",
                    r'session\.hook\("compaction"',
                ),
                note="V2 session compaction hook in ~/.config/opencode/plugins/harness.ts",
            ),
            "pi": Cell(
                parity="aligned",
                mode="native",
                artifacts=("~/.pi/agent/settings.json",),
                evidence=Evidence(
                    kind="probe", ref="file_exists", date=_PROBED_2026_08_29
                ),
                probe=_exists(".pi/agent/settings.json"),
                note="native compaction settings plus extension status",
            ),
            "omp": Cell(
                parity="aligned",
                mode="native",
                artifacts=("~/.omp/agent/APPEND_SYSTEM.md",),
                evidence=Evidence(
                    kind="probe", ref="file_exists", date=_PROBED_2026_08_29
                ),
                probe=_exists(".omp/agent/APPEND_SYSTEM.md"),
                note=(
                    "compaction preservation contract inlined with shared harness "
                    "instructions"
                ),
            ),
            "antigravity": Cell(
                parity="aligned",
                mode="adapter",
                surface="rules/AGENTS.md",
                artifacts=("~/.agents/harness/adapters/antigravity/rules/AGENTS.md",),
                evidence=Evidence(
                    kind="probe",
                    ref="file_contains",
                    date="2026-12-10",
                ),
                probe=_contains(
                    ".agents/harness/adapters/antigravity/rules/AGENTS.md",
                    r"# Context Compaction Preservation",
                ),
                note=(
                    "compaction preservation contract inlined in generated "
                    "Antigravity plugin rules/AGENTS.md"
                ),
            ),
            "crush": Cell(
                parity="aligned",
                mode="native",
                artifacts=("~/.config/crush/shared-harness.md",),
                evidence=Evidence(
                    kind="probe", ref="file_exists", date=_PROBED_2026_08_29
                ),
                probe=_exists(".config/crush/shared-harness.md"),
                note=(
                    "compaction preservation contract inlined in the generated "
                    "crush context file"
                ),
            ),
        },
    ),
    Capability(
        id="sessions.transcript_store",
        domain="sessions",
        title="Transcript store location",
        priority="p1",
        contract=(
            "Transcripts land in the store recorded in SESSION_STORES in "
            "scripts/harness_paths.py, with the env override confirmed."
        ),
        canonical=("~/scripts/harness_paths.py",),
    ),
    Capability(
        id="sessions.resume",
        domain="sessions",
        title="Resume a prior session",
        priority="p1",
        contract="A prior session can be resumed by id from the CLI.",
    ),
    Capability(
        id="sessions.export",
        domain="sessions",
        title="Transcript export",
        priority="p2",
        contract=(
            "A session transcript can be exported to a file in a documented format."
        ),
    ),
    Capability(
        id="providers.auth",
        domain="providers",
        title="Authentication and credential store",
        priority="p1",
        contract="How the harness authenticates and where it stores the credential.",
    ),
    Capability(
        id="providers.custom_endpoint",
        domain="providers",
        title="Self-hosted or proxy endpoint",
        priority="p2",
        contract=(
            "Whether a self-hosted or proxy endpoint can be configured, and by "
            "which key."
        ),
    ),
    Capability(
        id="profiles.named",
        domain="profiles",
        title="Named config profiles",
        priority="p2",
        contract=(
            "Whether the harness supports named config profiles switchable per "
            "invocation."
        ),
    ),
    Capability(
        id="profiles.project_overrides",
        domain="profiles",
        title="Repository config overrides",
        priority="p1",
        contract=(
            "Whether a repository can override global harness config, and which "
            "keys it may override."
        ),
    ),
    Capability(
        id="ui.statusline",
        domain="ui",
        title="Custom status line",
        priority="p2",
        contract=(
            "Whether a custom status line can be configured, and by which key or "
            "script."
        ),
    ),
    Capability(
        id="ui.theme",
        domain="ui",
        title="Theme and light/dark detection",
        priority="p2",
        contract=(
            "Whether the colour theme is configurable and honours terminal "
            "light/dark detection."
        ),
    ),
    Capability(
        id="ui.keybindings",
        domain="ui",
        title="Remappable keybindings",
        priority="p2",
        contract="Whether interactive keybindings are remappable, and where.",
    ),
    Capability(
        id="ui.notifications",
        domain="ui",
        title="Idle and completion notifications",
        priority="p2",
        contract=(
            "Whether the harness can emit a desktop or terminal notification on "
            "idle or completion."
        ),
        cells={
            "omp": Cell(
                parity="aligned",
                mode="adapter",
                surface=(
                    "completion.notify / error.notify / ask.notify settings; "
                    "terminal.programStatus (OSC 7501)"
                ),
                artifacts=(
                    "~/.omp/agent/extensions/cmux-attention.ts",
                    "~/.omp/agent/shared/cmux-attention.ts",
                ),
                evidence=Evidence(
                    kind="runtime",
                    ref="cmux notify + OSC 7501 blocked state",
                    date=_PROBED_2026_10_29,
                ),
                note=(
                    "omp emits a desktop notification on completion, error, and "
                    "ask, and reports blocked/working/done/error over OSC 7501. "
                    "The cmux-attention extension bridges approval prompts "
                    "(omp's own gate and any extension dialog, including the "
                    "shared harness guard) into a cmux notification, which "
                    "drives the tab unread badge and the attention ring."
                ),
                probe=_contains(
                    ".omp/agent/extensions/cmux-attention.ts", r"raiseAttention"
                ),
            ),
        },
    ),
    Capability(
        id="maintenance.audit",
        domain="maintenance",
        title="Deterministic parity audit",
        priority="p1",
        contract="Parity can be generated, checked, and audited deterministically.",
        canonical=("~/scripts/agent-harnesses.py", "~/docs/agent-harnesses.json"),
        verify="just harness-check",
        cells={
            slug: Cell(
                parity="aligned",
                mode="shared",
                artifacts=(_SHARED,),
                evidence=Evidence(
                    kind="probe", ref="file_exists", date=_PROBED_2026_08_29
                ),
                probe=_exists("docs/agent-harnesses.json"),
            )
            for slug in HARNESSES
        },
    ),
    Capability(
        id="maintenance.config_validation",
        domain="maintenance",
        title="Non-interactive config validation",
        priority="p1",
        contract=(
            "The harness can validate its own config non-interactively, so parity "
            "checks can prove the generated config parses."
        ),
        verify="python3 scripts/agent-harnesses.py validate",
        cells={
            "opencode": Cell(
                parity="aligned",
                mode="native",
                surface="opencode debug config",
                evidence=Evidence(
                    kind="probe", ref="cli_exit_zero", date=_PROBED_2026_08_29
                ),
                probe={"kind": "cli_exit_zero", "args": "debug config"},
            ),
            "pi": Cell(
                parity="aligned",
                mode="native",
                surface="pi list --no-approve",
                evidence=Evidence(
                    kind="probe", ref="cli_exit_zero", date=_PROBED_2026_08_29
                ),
                probe={"kind": "cli_exit_zero", "args": "list --no-approve"},
            ),
        },
    ),
]

DIVERGENCES: list[Divergence] = [
    Divergence(
        id="codex-commands-replaced-by-skills",
        title="Codex removed custom slash commands in favor of skills",
        capability="commands.active",
        reason=(
            "Codex deprecated and removed custom prompts (~/.codex/prompts) "
            "starting in codex-cli 0.117.0 (openai/codex#16115, #15941), "
            "directing users to invoke shared workflows as `$skill` instead."
        ),
        coping=(
            "Shared workflows reach Codex through `~/.agents/skills` (`$skill` "
            "invocation) rather than generated slash-command prompt files."
        ),
        evidence=Evidence(
            kind="source",
            ref="https://github.com/openai/codex/pull/16115",
            version="codex-cli 0.174.0",
            date="2026-12-10",
        ),
    ),
    Divergence(
        id="crush-no-custom-commands",
        title="Crush lacks user-defined slash commands and is queued for removal",
        capability="commands.active",
        reason=(
            "Crush exposes no user-defined slash-command surface without "
            "forking shared SKILL.md frontmatter, and Crush harness support "
            "is unused and queued for removal."
        ),
        coping=(
            "Do not fork shared skills for Crush; retire Crush in a dedicated "
            "control-plane removal change modeled after "
            "`2026-11-08-remove-cursor-and-grok-harness-support`."
        ),
        evidence=Evidence(
            kind="local",
            ref="docs/decisions/2026-12-10-clear-harness-parity-audit-open-items.md",
            date="2026-12-10",
        ),
    ),
    Divergence(
        id="crush-no-custom-agents",
        title="Crush lacks user-defined agents and is queued for removal",
        capability="agents.specialists",
        reason=(
            "Crush ships only built-in coder and task agents "
            "(charmbracelet/crush#3269), and Crush harness support is unused "
            "and queued for removal."
        ),
        coping=(
            "Do not track Crush agent parity further; retire Crush in a "
            "dedicated control-plane removal change."
        ),
        evidence=Evidence(
            kind="local",
            ref="docs/decisions/2026-12-10-clear-harness-parity-audit-open-items.md",
            date="2026-12-10",
        ),
    ),
    Divergence(
        id="crush-guard-unconfigured-retiring",
        title="Crush live guard verification deferred to Crush removal",
        capability="hooks.safety",
        reason=(
            "No Crush provider is configured because Crush is unused, and the "
            "owner decided to remove Crush harness support rather than "
            "provision and maintain it."
        ),
        coping=(
            "Keep the generated Crush PreToolUse shim covered by "
            "`tests/ness-shims.bats` until Crush is removed in its own "
            "control-plane change."
        ),
        evidence=Evidence(
            kind="local",
            ref="docs/decisions/2026-12-10-clear-harness-parity-audit-open-items.md",
            date="2026-12-10",
        ),
    ),
    Divergence(
        id="crush-permissions-retiring",
        title="Crush native permission blocklists omitted while retiring Crush",
        capability="permissions.rules",
        reason=(
            "Adding crushrc `permissions block` generation is unnecessary work "
            "for an unused harness queued for removal."
        ),
        coping=(
            "Rely on the existing `harness-guard.sh` hook until Crush is "
            "removed from the generator and registry."
        ),
        evidence=Evidence(
            kind="local",
            ref="docs/decisions/2026-12-10-clear-harness-parity-audit-open-items.md",
            date="2026-12-10",
        ),
    ),
]


def cell_for(capability: Capability, slug: str) -> Cell:
    """Return the declared cell, or an all-unknown cell when none is declared.

    This is what lets an unresearched capability render as unknown for every
    harness without writing seven stub cells per capability.
    """
    declared = capability.cells.get(slug)
    if declared is not None:
        return declared
    return Cell(parity="unknown")


def validate_registry() -> list[str]:
    """Return registry invariant violations, empty when the registry is clean."""
    errors: list[str] = []
    seen: set[str] = set()
    divergence_ids = {item.id for item in DIVERGENCES}
    capability_ids = {item.id for item in CAPABILITIES}

    for capability in CAPABILITIES:
        label = capability.id
        if label in seen:
            errors.append(f"capability {label} is declared twice")
        seen.add(label)
        domain, _, name = label.partition(".")
        if capability.domain not in DOMAINS:
            errors.append(f"capability {label} has unknown domain {capability.domain}")
        if not name or domain != capability.domain:
            errors.append(f"capability {label} id is not '{capability.domain}.<name>'")
        if capability.priority not in PRIORITIES:
            errors.append(
                f"capability {label} has priority {capability.priority!r}, "
                f"expected one of {'|'.join(PRIORITIES)}"
            )
        if not capability.contract:
            errors.append(f"capability {label} has no contract sentence")
        if not capability.title:
            errors.append(f"capability {label} has no title")

        for slug, cell in capability.cells.items():
            errors.extend(_cell_errors(label, slug, cell, divergence_ids))

    for divergence in DIVERGENCES:
        if divergence.capability not in capability_ids:
            errors.append(
                f"divergence {divergence.id} names unknown capability "
                f"{divergence.capability}"
            )
        if divergence.evidence.kind not in EVIDENCE_KINDS:
            errors.append(
                f"divergence {divergence.id} has evidence kind "
                f"{divergence.evidence.kind!r}"
            )
    return errors


def _cell_errors(
    label: str, slug: str, cell: Cell, divergence_ids: set[str]
) -> list[str]:
    """Return invariant violations for one declared cell."""
    errors: list[str] = []
    where = f"{label}[{slug}]"
    if slug not in HARNESSES:
        errors.append(f"{where} is not a known harness slug")
    if cell.parity not in PARITY_STATES:
        errors.append(
            f"{where} has parity {cell.parity!r}, expected one of "
            f"{'|'.join(PARITY_STATES)}"
        )
    if cell.mode not in MODES:
        errors.append(f"{where} has mode {cell.mode!r}")
    if cell.evidence.kind not in EVIDENCE_KINDS:
        errors.append(f"{where} has evidence kind {cell.evidence.kind!r}")

    if cell.parity == "divergent":
        if not cell.divergence:
            errors.append(f"{where} is divergent without a divergence id")
        elif cell.divergence not in divergence_ids:
            errors.append(f"{where} names unknown divergence {cell.divergence}")
        if cell.next_action:
            errors.append(
                f"{where} is divergent and must not carry a next_action; a "
                "permanent difference is never owed work"
            )
    elif cell.divergence:
        errors.append(f"{where} names a divergence but parity is {cell.parity!r}")

    if cell.parity in {"partial", "blocked"} and not cell.next_action:
        errors.append(f"{where} is {cell.parity} without a next_action")

    if cell.parity == "unknown":
        # `surface` is deliberately permitted here: the 72 cells migrated from
        # ATTRIBUTE_MAPPINGS record how each harness expresses a capability,
        # which was researched long before any parity verdict. Dropping that
        # prose to satisfy this rule would destroy recorded research.
        if cell.evidence.kind != "none":
            errors.append(
                f"{where} is unknown but claims {cell.evidence.kind} evidence"
            )
        if cell.next_action:
            errors.append(f"{where} is unknown but carries a next_action")
        if cell.probe is not None:
            errors.append(f"{where} is unknown but declares a probe")
    elif cell.evidence.kind == "none":
        errors.append(f"{where} claims parity {cell.parity} with no evidence")

    if cell.probe is not None:
        kind = cell.probe.get("kind", "")
        if kind not in PROBE_KINDS:
            errors.append(f"{where} declares probe kind {kind!r}")
    return errors


def coverage(capabilities: list[Capability]) -> tuple[int, int]:
    """Return (cells with evidence, total cells) across every harness."""
    verified = sum(
        1
        for capability in capabilities
        for slug in HARNESSES
        if cell_for(capability, slug).evidence.kind != "none"
    )
    return verified, len(capabilities) * len(HARNESSES)


def escape_cell(value: str) -> str:
    """Escape a value for embedding in a markdown table cell."""
    return value.replace("|", "\\|").replace("\n", "<br>")
