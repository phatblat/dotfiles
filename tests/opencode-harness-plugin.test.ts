// Behavioral tests for .config/opencode/plugins/harness.ts
// Copyright: Ben Chatelain. MIT.

import { afterEach, beforeEach, describe, expect, mock, test } from "bun:test";
import { chmodSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import * as nodeOs from "node:os";
import { join } from "node:path";

let fakeHomeDir = nodeOs.homedir();
mock.module("node:os", () => ({
  ...nodeOs,
  homedir: () => fakeHomeDir,
}));

const { default: plugin } = await import("../.config/opencode/plugins/harness.ts");

type Before = (event: any) => void;

async function loadBeforeHook(directory: string): Promise<Before> {
  let before: Before | undefined;
  const ctx = {
    location: { directory },
    session: { hook: async () => ({ dispose() {} }) },
    tool: {
      hook: async (name: string, fn: Before) => {
        if (name === "execute.before") before = fn;
        return { dispose() {} };
      },
    },
  };
  await plugin.setup(ctx);
  expect(before).toBeDefined();
  return before!;
}

// Fake ness appends one record per call: "<cwd>|<path or command>".
function installFakeNess(home: string, log: string) {
  const binDir = join(home, ".local", "bin");
  mkdirSync(binDir, { recursive: true });
  const path = join(binDir, "ness");
  writeFileSync(
    path,
    `#!/usr/bin/env bash
cwd=""; target=""
while [ $# -gt 0 ]; do
  case "$1" in
    --cwd) cwd="$2"; shift 2;;
    --path|--command) target="$2"; shift 2;;
    *) shift;;
  esac
done
printf '%s|%s\\n' "$cwd" "$target" >> "${log}"
case "$target" in
  *.pem) printf '{"decision":"deny","reason":"protected"}'; exit 2;;
  *needs-approval*) printf '{"decision":"prompt","reason":"approve me"}';;
  *) printf '{"decision":"allow"}';;
esac
`,
    "utf8",
  );
  chmodSync(path, 0o755);
}

describe("OpenCode harness guard plugin", () => {
  let home: string;
  let log: string;

  beforeEach(() => {
    home = mkdtempSync(join(nodeOs.tmpdir(), "oc-guard-test-"));
    fakeHomeDir = home;
    log = join(home, "calls.log");
    installFakeNess(home, log);
  });

  afterEach(() => {
    rmSync(home, { recursive: true, force: true });
  });

  const calls = () => readFileSync(log, "utf8").trim().split("\n");

  test("blocks a protected file reached only through the grep include filter", async () => {
    const before = await loadBeforeHook(home);
    expect(() => before({ tool: "grep", input: { pattern: "x", include: "*.pem" } })).toThrow("protected");
    expect(calls()).toEqual([`${home}|${home}`, `${home}|${join(home, "*.pem")}`]);
  });

  test("blocks a protected file reached only through the glob pattern", async () => {
    const before = await loadBeforeHook(home);
    expect(() => before({ tool: "glob", input: { pattern: "**/*.pem" } })).toThrow("protected");
  });

  test("resolves a relative workdir against the session directory", async () => {
    const before = await loadBeforeHook(home);
    before({ tool: "bash", input: { command: "ls", workdir: "sub/dir" } });
    expect(calls()).toEqual([`${join(home, "sub", "dir")}|ls`]);
  });

  test("expands ~/ in workdir and keeps absolute paths", async () => {
    const before = await loadBeforeHook("/somewhere/else");
    before({ tool: "bash", input: { command: "ls", cwd: "~/proj" } });
    before({ tool: "bash", input: { command: "ls", cwd: "/abs/dir" } });
    expect(calls()).toEqual([`${join(home, "proj")}|ls`, "/abs/dir|ls"]);
  });

  test("turns a prompt verdict into a block because OpenCode cannot ask", async () => {
    const before = await loadBeforeHook(home);
    expect(() => before({ tool: "bash", input: { command: "needs-approval" } })).toThrow(/approve me/);
  });

  test("fails closed when ness is missing", async () => {
    rmSync(join(home, ".local", "bin", "ness"));
    const before = await loadBeforeHook(home);
    expect(() => before({ tool: "bash", input: { command: "ls" } })).toThrow("Shared guard failed closed");
  });
});
