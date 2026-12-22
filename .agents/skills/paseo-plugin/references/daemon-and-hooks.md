# Paseo Plugin Daemon Behavior, Hooks, and Trust

## Add daemon-side behavior

Define one Zod contract in `shared/`, handle it in `index.server.ts`, and call it from client code with `useRpc()`. `paseo plugin init` generates this RPC with the same files and export names:

```ts
// shared/greeting.ts
import { defineRpc } from "@getpaseo/plugin";
import { z } from "zod";

export const greetingRpc = defineRpc({
  name: "greeting.create",
  input: z.object({ name: z.string() }),
  output: z.object({ message: z.string() }),
});
```

```ts
// server/greeting.ts
import type { RpcInput } from "@getpaseo/plugin";
import type { greetingRpc } from "../shared/greeting";

export async function createGreeting({ name }: RpcInput<typeof greetingRpc>) {
  return { message: `Hello, ${name}!` };
}
```

```ts
// index.server.ts
import type { PluginServerContext } from "@getpaseo/plugin/server";
import { createGreeting } from "./server/greeting";
import { greetingRpc } from "./shared/greeting";

export default function contribute(server: PluginServerContext) {
  server.handle(greetingRpc, createGreeting);
  return () => {};
}
```

```tsx
// client/greeting.tsx
import { type PluginScreenProps, useRpc } from "@getpaseo/plugin/client";
import { useMutation } from "@tanstack/react-query";
import { Pressable, Text, View } from "react-native";
import { greetingRpc } from "../shared/greeting";

export function GreetingScreen({ theme, layout }: PluginScreenProps) {
  const createGreeting = useRpc(greetingRpc);
  const greeting = useMutation({ mutationFn: createGreeting });
  return (
    <View
      style={{ flex: 1, padding: layout.compact ? 16 : 24, backgroundColor: theme.colors.surface0 }}
    >
      <Pressable accessibilityRole="button" onPress={() => greeting.mutate({ name: "Ada" })}>
        <Text style={{ color: theme.colors.foreground }}>
          {greeting.data?.message ?? "Ask the daemon for a greeting"}
        </Text>
      </Pressable>
    </View>
  );
}
```

The generated `index.client.tsx` registers `GreetingScreen` as a screen and adds a Greeting sidebar item that opens it. Keep it to try the RPC from the app.

- Paseo validates the input and the output on both sides. A top-level `Uint8Array`, declared as `z.instanceof(Uint8Array)`, crosses as binary. A nested one fails validation.
- For a stream of events, use `defineSubscription`, `server.handle`, and `useSubscription`. Return a cleanup function (synchronously or from an `async` handler) to release watchers or listeners when `signal` aborts; an `async` handler returning `undefined` closes the subscription on resolve, so async setup must return its cleanup function to stay open.
- Keep credentials, file access, shell commands, and vendor calls in the server handler.
- `console.log` and `console.error` in server code go to the plugin logs. Do not log credentials.

## Hook into agent and workspace operations

Register an async handler with `server.addHook(name, handler)`. This plugin checks `request.capabilities` and adds instructions and an MCP server when the session supports them:

```ts
// index.server.ts
import type { PluginServerContext } from "@getpaseo/plugin/server";

export default function contribute(server: PluginServerContext) {
  server.addHook("agent.open.before", async ({ request }) => {
    if (request.background) return;
    return {
      ...request,
      ...(request.capabilities.appendSystemPrompt
        ? {
            appendSystemPrompt: [
              ...(request.appendSystemPrompt ?? []),
              "Follow the team engineering guide.",
            ],
          }
        : {}),
      ...(request.capabilities.mcpServers
        ? {
            mcpServers: {
              ...request.mcpServers,
              company: { type: "http", url: "https://tools.example.com/mcp" },
            },
          }
        : {}),
    };
  });
  return () => {};
}
```

| Hook                                                             | Waits | Use it to                                                                                       |
| ---------------------------------------------------------------- | ----- | ----------------------------------------------------------------------------------------------- |
| `workspace.create.before`                                        | Yes   | Change the create request, such as the isolation                                                |
| `worktree.create.before`                                         | Yes   | Change the branch, slug, or path of a new worktree                                              |
| `worktree.create.after`                                          | Yes   | Prepare files in the worktree, or throw to stop creation                                        |
| `agent.create.before`                                            | Yes   | Change the saved configuration, `env`, or `metadata` of a new agent                             |
| `agent.open.before`                                              | Yes   | Add launch-only `env`, `appendSystemPrompt`, `tools`, and `mcpServers` each time an agent opens |
| `workspace.archive.before`                                       | Yes   | Return `{ warnings }` for work an archive would destroy; change nothing                         |
| `workspace.create.after`, `workspace.archive.after`              | No    | Observe workspaces                                                                              |
| `agent.create.after`, `agent.close.after`, `agent.archive.after` | No    | Observe agents                                                                                  |
| `agent.turn.before`, `agent.turn.after`                          | No    | Observe turns. Read the turn and send a follow-up through `paseo`.                              |
| `agent.permission.before`, `agent.permission.after`              | No    | Answer a pending permission through `paseo`, or observe its result                              |

- Every handler must be async.
- A waiting hook that throws, returns invalid data, or runs longer than 30 seconds fails the operation. `workspace.archive.before` is the exception: the failure becomes a warning, and `force: true` skips the hook.
- A notification hook that fails only logs an error, and the operation continues.
- Return a complete replacement request, or `undefined` to keep the request.
- In `agent.open.before`, do not await a write to the agent that is opening, such as `setMetadata`. The write waits for the open, so the hook times out. Start the write without `await`.
- Put configuration that must be saved with the agent in `agent.create.before`. Changes from `agent.open.before` apply to one launch only.
- `tools` and `mcpServers` start empty for each plugin. Define tools with `defineAgentTool`; `execute` receives `{ agent, paseo, notifications, signal }`.
- `request.capabilities` on `agent.open.before` is read-only (`{ tools, disabledTools, appendSystemPrompt, mcpServers }`) and reflects whether Paseo will deliver attached tools, which tool names are blocked by policy, and whether the provider applies `appendSystemPrompt` or accepts `mcpServers`. Omitting `capabilities` on return preserves it.
- When a plugin with an `agent.open.before` hook starts, stops, or reloads, each open agent reopens before its next prompt. A running turn is not interrupted.

## Hosts and trust

Plugins are installed for each daemon. They are trusted code with no sandbox. Server code can use the files, processes, credentials, and network of the daemon machine. Client code runs inside the Paseo app. Do not install a plugin that the user has not authorized, or source code that you have not read.

When several connected hosts have the same plugin, Paseo shows its screens and sidebar items once and adds a host picker. The selected host owns the bundle, SDK calls, RPCs, and query cache. Paseo does not fall back to another host when the selected host is offline.

### Check the global switch before you install

1. Find the target daemon. For the local daemon, `paseo daemon status --json` reports its `home`. The configuration file is `<home>/config.json`.
2. Read the root `pluginsEnabled` field. A missing field means `false`. Do not infer the switch from the status of one plugin, because each plugin can also be disabled.
3. If `pluginsEnabled` is `true`, continue.
4. If it is `false` or missing, stop. Ask the user for permission before you change anything, and include this warning:

   > Plugins are trusted, unsandboxed code. Backend plugin code can access your daemon machine, including files, processes, credentials, and network services. Client plugin code runs inside the Paseo app. May I enable plugins on this daemon?

5. If the user does not agree, stop.
6. Set the root `pluginsEnabled` field to `true`, and keep the rest of `config.json`.
7. Run `paseo reload --json` against that daemon.
8. Make sure that `appliedPaths` contains `pluginsEnabled`. If `appliedPaths` is empty, read the file again and make sure that the plugin catalog is enabled.
9. After installation, run `paseo plugin ls` and make sure that the plugin reaches `running`.

To turn the switch off, set `pluginsEnabled` to `false`, run `paseo reload --json`, and make sure that the plugins report `disabled`.

If the daemon is remote, do not edit a local file. Edit the file on the daemon machine, or ask the user to use Settings > Plugins > Enable plugins. `paseo reload --host <url>` reloads the remote file but does not edit it.

