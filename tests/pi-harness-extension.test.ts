// Behavioral tests for .pi/agent/extensions/harness.ts
// Copyright: Ben Chatelain. MIT.

import { afterEach, beforeEach, describe, expect, mock, test } from "bun:test";
import { chmodSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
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

  test("ignores unrelated tools without invoking ness", async () => {
    const handlers = registerExtension();
    const onTool = handlers.get("tool_call")!;
    // No fake ness installed — if ness were called, this would fail closed.
    const res = await onTool(
      { toolName: "grep", input: { pattern: "foo" } },
      { cwd: resolve("."), hasUI: false, ui: {} },
    );
    expect(res).toBeUndefined();
  });
});
