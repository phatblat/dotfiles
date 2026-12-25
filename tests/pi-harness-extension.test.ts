// Behavioral tests for .pi/agent/extensions/harness.ts
// Copyright: Ben Chatelain. MIT.

import { afterEach, beforeEach, describe, expect, mock, test } from "bun:test";
import { chmodSync, existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import * as nodeOs from "node:os";
import { join, resolve } from "node:path";

let fakeHomeDir = nodeOs.homedir();
mock.module("node:os", () => ({
  ...nodeOs,
  homedir: () => fakeHomeDir,
}));

const { default: harnessExtension } = await import("../.pi/agent/extensions/harness.ts");

type Handler = (event: any, ctx: any) => any;

function registerExtension() {
  const handlers = new Map<string, Handler>();
  const api = {
    on(event: string, fn: Handler) {
      handlers.set(event, fn);
    },
  };
  harnessExtension(api as any);
  return handlers;
}

function makeFakeNess(fakeHome: string, argvLog: string) {
  const binDir = join(fakeHome, ".local", "bin");
  mkdirSync(binDir, { recursive: true });
  const nessPath = join(binDir, "ness");
  writeFileSync(
    nessPath,
    `#!/usr/bin/env bash
printf '%s\\n' "$@" > "${argvLog}"
printf '%s' "\${FAKE_NESS_OUT:-}"
exit "\${FAKE_NESS_EXIT:-0}"
`,
    "utf8",
  );
  chmodSync(nessPath, 0o755);
  return nessPath;
}

describe("Pi harness guard extension", () => {
  let originalHome: string | undefined;
  let originalOut: string | undefined;
  let originalExit: string | undefined;
  let tmpHome: string;
  let argvLog: string;

  beforeEach(() => {
    originalHome = process.env.HOME;
    originalOut = process.env.FAKE_NESS_OUT;
    originalExit = process.env.FAKE_NESS_EXIT;
    tmpHome = mkdtempSync(join(nodeOs.tmpdir(), "pi-guard-test-"));
    fakeHomeDir = tmpHome;
    argvLog = join(tmpHome, "argv.log");
    process.env.HOME = tmpHome;
    delete process.env.FAKE_NESS_OUT;
    delete process.env.FAKE_NESS_EXIT;
  });

  afterEach(() => {
    if (originalHome === undefined) delete process.env.HOME;
    else process.env.HOME = originalHome;
    if (originalOut === undefined) delete process.env.FAKE_NESS_OUT;
    else process.env.FAKE_NESS_OUT = originalOut;
    if (originalExit === undefined) delete process.env.FAKE_NESS_EXIT;
    else process.env.FAKE_NESS_EXIT = originalExit;
    rmSync(tmpHome, { recursive: true, force: true });
  });

  test("sets harness status on session_start", () => {
    const handlers = registerExtension();
    const statuses: Array<[string, string]> = [];
    const onStart = handlers.get("session_start");
    expect(onStart).toBeDefined();
    onStart!({}, { ui: { setStatus: (k: string, v: string) => statuses.push([k, v]) } });
    expect(statuses).toEqual([["harness", "shared harness"]]);
  });

  test("fails closed when ness binary is missing", async () => {
    const handlers = registerExtension();
    const onTool = handlers.get("tool_call")!;
    const res = await onTool(
      { toolName: "bash", input: { command: "git status" } },
      { cwd: tmpHome, hasUI: false, ui: {} },
    );
    expect(res).toEqual({ block: true, reason: "Shared guard failed closed" });
  });

  test("fails closed on unparseable JSON from ness", async () => {
    makeFakeNess(tmpHome, argvLog);
    process.env.FAKE_NESS_OUT = "{not json";
    process.env.FAKE_NESS_EXIT = "2";
    const handlers = registerExtension();
    const onTool = handlers.get("tool_call")!;
    const res = await onTool(
      { toolName: "bash", input: { command: "echo hi" } },
      { cwd: tmpHome, hasUI: false, ui: {} },
    );
    expect(res).toEqual({ block: true, reason: "Shared guard failed closed" });
  });

  test("maps bash, read, write, and edit edits[] arguments (normalizing Pi paths) and allows clean calls", async () => {
    makeFakeNess(tmpHome, argvLog);
    process.env.FAKE_NESS_OUT = JSON.stringify({ decision: "allow" });
    const handlers = registerExtension();
    const onTool = handlers.get("tool_call")!;

    expect(
      await onTool(
        { toolName: "bash", input: { command: "git status" } },
        { cwd: tmpHome, hasUI: false, ui: {} },
      ),
    ).toBeUndefined();
    expect(readFileSync(argvLog, "utf8").trim().split("\n")).toEqual([
      "guard",
      "--harness",
      "pi",
      "--cwd",
      tmpHome,
      "--tool",
      "bash",
      "--command",
      "git status",
    ]);

    expect(
      await onTool(
        { toolName: "read", input: { path: "@notes.md" } },
        { cwd: tmpHome, hasUI: false, ui: {} },
      ),
    ).toBeUndefined();
    expect(readFileSync(argvLog, "utf8").trim().split("\n")).toEqual([
      "guard",
      "--harness",
      "pi",
      "--cwd",
      tmpHome,
      "--tool",
      "read",
      "--path",
      join(tmpHome, "notes.md"),
    ]);

    expect(
      await onTool(
        { toolName: "write", input: { path: "foo.txt", content: "hello" } },
        { cwd: tmpHome, hasUI: false, ui: {} },
      ),
    ).toBeUndefined();
    expect(readFileSync(argvLog, "utf8").trim().split("\n")).toEqual([
      "guard",
      "--harness",
      "pi",
      "--cwd",
      tmpHome,
      "--tool",
      "write",
      "--path",
      join(tmpHome, "foo.txt"),
      "--content",
      "hello",
    ]);

    expect(
      await onTool(
        {
          toolName: "edit",
          input: {
            path: "bar.txt",
            edits: [
              { oldText: "a", newText: "line1" },
              { oldText: "b", newText: "line2" },
            ],
          },
        },
        { cwd: tmpHome, hasUI: false, ui: {} },
      ),
    ).toBeUndefined();
    expect(readFileSync(argvLog, "utf8").trim().split("\n")).toEqual([
      "guard",
      "--harness",
      "pi",
      "--cwd",
      tmpHome,
      "--tool",
      "edit",
      "--path",
      join(tmpHome, "bar.txt"),
      "--content",
      "line1",
      "line2",
    ]);
  });

  test("blocks on deny (including non-zero exit with JSON stdout)", async () => {
    makeFakeNess(tmpHome, argvLog);
    process.env.FAKE_NESS_OUT = JSON.stringify({ decision: "deny", reason: "protected file" });
    process.env.FAKE_NESS_EXIT = "2";
    const handlers = registerExtension();
    const onTool = handlers.get("tool_call")!;
    const res = await onTool(
      { toolName: "write", input: { path: "/etc/passwd", content: "x" } },
      { cwd: tmpHome, hasUI: true, ui: {} },
    );
    expect(res).toEqual({ block: true, reason: "protected file" });
  });

  test("handles prompt: blocks without UI, confirms or rejects with UI", async () => {
    makeFakeNess(tmpHome, argvLog);
    process.env.FAKE_NESS_OUT = JSON.stringify({ decision: "prompt", reason: "confirm rm" });
    const handlers = registerExtension();
    const onTool = handlers.get("tool_call")!;

    const headless = await onTool(
      { toolName: "bash", input: { command: "rm -rf build" } },
      { cwd: tmpHome, hasUI: false, ui: {} },
    );
    expect(headless).toEqual({ block: true, reason: "confirm rm" });

    const rejected = await onTool(
      { toolName: "bash", input: { command: "rm -rf build" } },
      { cwd: tmpHome, hasUI: true, ui: { confirm: async () => false } },
    );
    expect(rejected).toEqual({ block: true, reason: "confirm rm" });

    const approved = await onTool(
      { toolName: "bash", input: { command: "rm -rf build" } },
      { cwd: tmpHome, hasUI: true, ui: { confirm: async () => true } },
    );
    expect(approved).toBeUndefined();
  });

  test("surfaces warn via ctx.ui.notify without blocking", async () => {
    makeFakeNess(tmpHome, argvLog);
    process.env.FAKE_NESS_OUT = JSON.stringify({ decision: "warn", reason: "heads up" });
    const handlers = registerExtension();
    const onTool = handlers.get("tool_call")!;
    const notices: Array<[string, string]> = [];
    const res = await onTool(
      { toolName: "bash", input: { command: "echo hi" } },
      { cwd: tmpHome, hasUI: true, ui: { notify: (msg: string, level: string) => notices.push([msg, level]) } },
    );
    expect(res).toBeUndefined();
    expect(notices).toEqual([["heads up", "warning"]]);
  });

  test("routes powershell to ness bash guard for allow and deny", async () => {
    makeFakeNess(tmpHome, argvLog);
    const handlers = registerExtension();
    const onTool = handlers.get("tool_call")!;

    process.env.FAKE_NESS_OUT = JSON.stringify({ decision: "allow" });
    expect(
      await onTool(
        { toolName: "powershell", input: { command: "Get-ChildItem" } },
        { cwd: tmpHome, hasUI: false, ui: {} },
      ),
    ).toBeUndefined();
    expect(readFileSync(argvLog, "utf8").trim().split("\n")).toEqual([
      "guard",
      "--harness",
      "pi",
      "--cwd",
      tmpHome,
      "--tool",
      "bash",
      "--command",
      "Get-ChildItem",
    ]);

    process.env.FAKE_NESS_OUT = JSON.stringify({
      decision: "deny",
      reason: "Dangerous command pattern detected",
    });
    process.env.FAKE_NESS_EXIT = "2";
    expect(
      await onTool(
        { toolName: "powershell", input: { command: "Remove-Item -Recurse -Force /" } },
        { cwd: tmpHome, hasUI: false, ui: {} },
      ),
    ).toEqual({ block: true, reason: "Dangerous command pattern detected" });
  });

  test("routes grep, find, and ls (defaulting omitted path to '.') to ness read guard and blocks protected paths", async () => {
    makeFakeNess(tmpHome, argvLog);
    const handlers = registerExtension();
    const onTool = handlers.get("tool_call")!;

    process.env.FAKE_NESS_OUT = JSON.stringify({
      decision: "deny",
      reason: "protected file blocked",
    });
    process.env.FAKE_NESS_EXIT = "2";

    expect(
      await onTool(
        { toolName: "grep", input: { pattern: "TOKEN", path: "~/.env" } },
        { cwd: tmpHome, hasUI: false, ui: {} },
      ),
    ).toEqual({ block: true, reason: "protected file blocked" });
    expect(readFileSync(argvLog, "utf8").trim().split("\n")).toEqual([
      "guard",
      "--harness",
      "pi",
      "--cwd",
      tmpHome,
      "--tool",
      "read",
      "--path",
      join(tmpHome, ".env"),
    ]);

    expect(
      await onTool(
        { toolName: "find", input: { pattern: "*", path: "@.ssh/id_ed25519" } },
        { cwd: tmpHome, hasUI: false, ui: {} },
      ),
    ).toEqual({ block: true, reason: "protected file blocked" });
    expect(readFileSync(argvLog, "utf8").trim().split("\n")).toEqual([
      "guard",
      "--harness",
      "pi",
      "--cwd",
      tmpHome,
      "--tool",
      "read",
      "--path",
      join(tmpHome, ".ssh/id_ed25519"),
    ]);

    const sshDir = join(tmpHome, ".ssh");
    mkdirSync(sshDir, { recursive: true });
    expect(
      await onTool(
        { toolName: "ls", input: {} },
        { cwd: sshDir, hasUI: false, ui: {} },
      ),
    ).toEqual({ block: true, reason: "protected file blocked" });
    expect(readFileSync(argvLog, "utf8").trim().split("\n")).toEqual([
      "guard",
      "--harness",
      "pi",
      "--cwd",
      sshDir,
      "--tool",
      "read",
      "--path",
      sshDir,
    ]);
  });

  test("forwards legacy top-level edit newText alongside edits[] and blocks secret content", async () => {
    makeFakeNess(tmpHome, argvLog);
    const handlers = registerExtension();
    const onTool = handlers.get("tool_call")!;
    const syntheticToken = ["sk", "synthetic1234567890abcdef"].join("-");

    process.env.FAKE_NESS_OUT = JSON.stringify({
      decision: "deny",
      reason: "secret-like content detected",
    });
    process.env.FAKE_NESS_EXIT = "2";

    expect(
      await onTool(
        {
          toolName: "edit",
          input: {
            path: "config.ts",
            oldText: "placeholder",
            newText: syntheticToken,
          },
        },
        { cwd: tmpHome, hasUI: false, ui: {} },
      ),
    ).toEqual({ block: true, reason: "secret-like content detected" });
    expect(readFileSync(argvLog, "utf8").trim().split("\n")).toEqual([
      "guard",
      "--harness",
      "pi",
      "--cwd",
      tmpHome,
      "--tool",
      "edit",
      "--path",
      join(tmpHome, "config.ts"),
      "--content",
      syntheticToken,
    ]);

    expect(
      await onTool(
        {
          toolName: "edit",
          input: {
            path: "config.ts",
            edits: [{ oldText: "a", newText: "header" }],
            newText: syntheticToken,
          },
        },
        { cwd: tmpHome, hasUI: false, ui: {} },
      ),
    ).toEqual({ block: true, reason: "secret-like content detected" });
    expect(readFileSync(argvLog, "utf8").trim().split("\n")).toEqual([
      "guard",
      "--harness",
      "pi",
      "--cwd",
      tmpHome,
      "--tool",
      "edit",
      "--path",
      join(tmpHome, "config.ts"),
      "--content",
      "header",
      syntheticToken,
    ]);
  });

  test("tolerates null and undefined tool input without throwing", async () => {
    makeFakeNess(tmpHome, argvLog);
    process.env.FAKE_NESS_OUT = JSON.stringify({ decision: "allow" });
    const handlers = registerExtension();
    const onTool = handlers.get("tool_call")!;
    for (const input of [undefined, null]) {
      expect(
        await onTool({ toolName: "bash", input }, { cwd: tmpHome, hasUI: false, ui: {} }),
      ).toBeUndefined();
      // argv ends with an empty --command value, which trim() drops from the log.
      expect(readFileSync(argvLog, "utf8").trim().split("\n").slice(-2)).toEqual(["bash", "--command"]);
    }
  });

  test("checks grep glob and find pattern filters as read targets", async () => {
    makeFakeNess(tmpHome, argvLog);
    process.env.FAKE_NESS_OUT = JSON.stringify({ decision: "allow" });
    const handlers = registerExtension();
    const onTool = handlers.get("tool_call")!;
    const ctx = { cwd: tmpHome, hasUI: false, ui: {} };

    await onTool({ toolName: "grep", input: { glob: "*.pem" } }, ctx);
    expect(readFileSync(argvLog, "utf8").trim().split("\n").slice(-3)).toEqual([
      "read",
      "--path",
      join(tmpHome, "*.pem"),
    ]);

    await onTool({ toolName: "find", input: { path: "keys", pattern: "id_rsa" } }, ctx);
    expect(readFileSync(argvLog, "utf8").trim().split("\n").slice(-1)).toEqual([
      join(tmpHome, "keys", "id_rsa"),
    ]);
  });

  test("blocks a protected file reached only through the grep glob filter", async () => {
    makeFakeNess(tmpHome, argvLog);
    // Fake ness denies every call whose path ends with .pem, allows the rest.
    writeFileSync(
      join(tmpHome, ".local", "bin", "ness"),
      `#!/usr/bin/env bash
printf '%s\\n' "$@" > "${argvLog}"
case "$*" in
  *.pem) printf '{"decision":"deny","reason":"protected"}'; exit 2;;
  *) printf '{"decision":"allow"}';;
esac
`,
      "utf8",
    );
    const handlers = registerExtension();
    const onTool = handlers.get("tool_call")!;
    const res = await onTool(
      { toolName: "grep", input: { glob: "*.pem" } },
      { cwd: tmpHome, hasUI: false, ui: {} },
    );
    expect(res).toEqual({ block: true, reason: "protected" });
  });

  test("ignores unrelated tools without invoking ness", async () => {
    const handlers = registerExtension();
    const onTool = handlers.get("tool_call")!;
    // No fake ness installed — if ness were called, this would fail closed.
    const res = await onTool(
      { toolName: "web_search", input: { query: "foo" } },
      { cwd: resolve("."), hasUI: false, ui: {} },
    );
    expect(res).toBeUndefined();
  });

  describe("mcp__ tools", () => {
    test("blocks outright without a UI and never consults ness", async () => {
      const handlers = registerExtension();
      const res = await handlers.get("tool_call")!(
        { toolName: "mcp__github__create_issue", input: {} },
        { cwd: tmpHome, hasUI: false, ui: {} },
      );
      expect(res.block).toBe(true);
      expect(res.reason).toContain("mcp__github__create_issue");
      expect(existsSync(argvLog)).toBe(false);
    });

    test("asks with a UI: allows on approval, blocks on refusal", async () => {
      const handlers = registerExtension();
      const onTool = handlers.get("tool_call")!;
      const ui = (answer: boolean) => ({ confirm: async () => answer });
      expect(
        await onTool({ toolName: "mcp__x__y", input: {} }, { cwd: tmpHome, hasUI: true, ui: ui(true) }),
      ).toBeUndefined();
      const refused = await onTool({ toolName: "mcp__x__y", input: {} }, { cwd: tmpHome, hasUI: true, ui: ui(false) });
      expect(refused.block).toBe(true);
    });
  });
});
