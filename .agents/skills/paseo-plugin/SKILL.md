---
name: paseo-plugin
description: Build, manage, debug, or publish trusted Paseo plugins and plugin contributions (UI panels, commands, hooks, tools, providers, SDK, RPC).
---

# Paseo plugins

Build or manage the plugin that the user asked for. Do the work yourself. Do not send the user to the docs in place of the work.

Use the user's request and the current conversation as input, including any arguments supplied with the skill invocation.

This skill gives the workflow, a map of every contribution, and the rules that break plugins most often. The public docs hold the complete contract of each contribution.

## Read the current contract

Before you write a contribution, read its section in the docs:

- In a Paseo checkout, read the files in `public-docs/plugins/`. They describe the API of that checkout, including unreleased changes.
- Elsewhere, fetch [https://paseo.sh/llms.txt](https://paseo.sh/llms.txt), then fetch the plugin pages that it lists.
- If the network is not available, continue from this skill.

| Page                                                            | Read it for                                                                                                      |
| --------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------- |
| [Quickstart](https://paseo.sh/docs/plugins.md)                  | A first plugin, installation, and reload                                                                         |
| [Reference](https://paseo.sh/docs/plugins/reference.md)         | Client contributions, host UI, the Paseo SDK, RPCs, usage sources, worktree managers, the CLI, and load failures |
| [Hooks](https://paseo.sh/docs/plugins/hooks.md)                 | Lifecycle hooks, payloads, ordering, agent tools, and MCP servers                                                |
| [Provider plugins](https://paseo.sh/docs/plugins/providers.md)  | Coding agents added as providers, direct or through ACP                                                          |
| [Sidebar views](https://paseo.sh/docs/plugins/sidebar-views.md) | Sidebar views and the ref queries that feed them                                                                 |
| [Publishing](https://paseo.sh/docs/plugins/publishing.md)       | The listing page, npm, Git, and the plugin registry                                                              |
| [Migration](https://paseo.sh/docs/plugins/migration.md)         | Plugins written before 0.8 runtime entries, and renamed APIs                                                     |

If the docs and this skill disagree, follow the docs.

## Choose the contributions

A plugin usually combines several contributions. For example, a slash command calls an RPC, the RPC handler appends a timeline row, and a renderer draws the row.

Build only on the registrations below. If no registration fits what the user wants, tell the user. Do not import Paseo internals or `@getpaseo/plugin/client/host`.

### Client contributions

Register these on `client` in `index.client.tsx`. Each returns a remover. `addHeaderButton` and `addComposerPill` return `{ update, remove }` instead.

| Registration                                    | Use it for                                                                                                                   | Docs section                                 | Example                             |
| ----------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------- | ----------------------------------- |
| `addScreen`                                     | A full page of plugin UI. Open it with `openScreen({ screenId, params })`.                                                   | Reference > Screens and sidebar items        | `hosts`                             |
| `addSidebarHeaderItem`, `addSidebarFooterItem`  | Sidebar rows, drawn with `SidebarRow`, that open a screen or a popover                                                       | Reference > Sidebar items                    | `hosts`                             |
| `addSidebarView`                                | A replacement for the sidebar list. The user selects it in Settings > Sidebar.                                               | Sidebar views                                | `sidebar-views`                     |
| `addWorkspaceRowBadgeItem`                      | Badges under each workspace title, drawn with `WorkspaceRowBadge`                                                            | Reference > Workspace row badge items        | `workspace-row-badges`              |
| `addWorkspacePanel`, `addAgentPanel`            | A tab beside agents, terminals, and files. Add `locations: ["explorer"]` to show it in the Explorer.                         | Reference > Workspace panels                 | `local-plugin`                      |
| `addFilePanel`                                  | A view or editor for files that match `files: { extensions, filenames }`                                                     | Reference > File panels                      | `pdf-panel`, `markdown-panel`       |
| `addCommandCenterItem`                          | A global, workspace, or agent entry in the Command Center. Pass `action` to run a registered action.                         | Reference > Command Center items             | `local-plugin`, `shortcuts`         |
| `addAction`, `addKeybinding`                    | A named action the user can run with a key, rebind in Settings > Shortcuts, and find in the Command Center                   | Reference > Actions and keyboard shortcuts   | `shortcuts`                         |
| `addSlashCommand`                               | A `/name args` command that runs plugin code and sends nothing to the agent                                                  | Reference > Slash commands                   | `translations`                      |
| `addHeaderButton`                               | An action, menu, or popover in the workspace header                                                                          | Reference > Header buttons                   | `buttons`                           |
| `addComposerPillItem`                           | Declarative pills above the composer of visible agent tabs, drawn with `ComposerPill`                                        | Reference > Composer pills                   |                                     |
| `addComposerPill`                               | An imperative button above the composer of one agent, beside Tasks and Subagents                                             | Reference > Composer pills                   | `local-plugin`                      |
| `addComposerItem`                               | Composer controls that change the prompt, model, mode, provider options, or agent metadata through `useComposer()`           | Reference > Composer items                   | `composer-controls`                 |
| `addNewWorkspaceItem`                           | A field on the New workspace screen that sets the branch, base, isolation, or workspace metadata through `useNewWorkspace()` | Reference > New workspace items              | `new-workspace-issues`              |
| `addAttachmentSource`                           | Outside resources, such as issues, that the user searches and attaches to a prompt                                           | Reference > Add a composer attachment source | `linear`                            |
| `addSettingsScreen`                             | A settings tab for the plugin under Settings > Plugins                                                                       | Reference > Settings screens                 | `settings`                          |
| `addTheme`                                      | A light or dark palette under Settings > Appearance                                                                          | Reference > Contribute a theme               | `catppuccin`                        |
| `addChatFooterItem`                             | Scrolling per-agent cards at the bottom of interactive chats, before turn status and approvals                               | Reference > Chat footer items                | `chat-footer-items`                 |
| `addTimelineTransformer`, `addTimelineRenderer` | Replacing, splitting, or hiding a built-in timeline item, also while it streams                                              | Reference > Timeline items                   | `inline-thinking`, `timeline-items` |

Examples live in [`plugin-examples/`](https://github.com/getpaseo/paseo/tree/main/plugin-examples).

The client context also has `paseo`, `rpc`, `subscribe`, `openScreen`, `workspaceLayout`, `sidebarView`, `openSettings`, `composers`, `playAudio`, and `i18n`. Import hooks such as `usePaseo`, `useRpc`, `useSubscription`, `useSettings`, `useWorkspace`, `useAgent`, `useTabState`, `useActionScope`, and `useActionHandler` from `@getpaseo/plugin/client`.

An action with no `run` does nothing until a mounted component handles it. Call `useActionScope(name)` in a screen, panel, or popover, and `useActionHandler(actionId, handler, { scope })` inside it. A binding with `scope` fires only while that scope is active, and the innermost active scope wins. Show the current keys with `<Shortcut action="id" />` from `/client/ui`. Set `requirements.app` to `">0.19.2"` when you use these.

### Server contributions

Register these on `server` in `index.server.ts`.

| Registration                | Use it for                                                                                    | Docs section                                                                       | Example                                       |
| --------------------------- | --------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------- | --------------------------------------------- |
| `handle(contract, handler)` | Plugin RPCs from `defineRpc` and event streams from `defineSubscription`                      | Reference > Add plugin-specific backend behavior and Stream events from the daemon | `diff-watch`                                  |
| `addHook(name, handler)`    | Changing or observing workspace, worktree, and agent operations                               | Hooks                                                                              | `lifecycle-actions`, `lifecycle-logger`       |
| `registerSettings`          | A persisted settings document from `defineSettings` that server code reads                    | Reference > Settings screens                                                       | `settings`                                    |
| `registerProvider`          | A coding agent as a Paseo provider. Use `runAcpProvider` from `/server/acp` for an ACP agent. | Provider plugins                                                                   | `provider-direct`, `provider-acp-transformer` |
| `registerUsageSource`       | Quota reports for the logins of a provider, with helpers from `/server/usage`                 | Reference > Usage sources                                                          |                                               |
| `registerWorktreeManager`   | An outside tool, such as Worktrunk, that creates, removes, and restores Git worktrees         | Reference > Worktree managers                                                      | `worktrunk`                                   |

`server.notifications.send({ title, body, key, open, data })` notifies the user. The result's `status` is `sent`, `suppressed` (`reason: "focused"`, the user is already looking at the agent in `open`), `deduplicated`, or `rate_limited`. Handle `suppressed` where you return or switch on the result, including any Zod output schema that carries it. See Reference > Notifications and the `notifications` example.

Server handlers and hooks receive `{ paseo }`. Call `paseo.agents.ref(id).timeline.append(item)` to put a plugin-owned row in an agent timeline. `@getpaseo/plugin/server` also exports `defineAgentTool`, `execCommand`, `spawnProcess`, and `terminateProcess`. Tools defined with `defineAgentTool` receive `{ agent, paseo, notifications, signal }` in `execute` (`AgentToolContext`).

Do not write `server.on` or `server.before`. They are deprecated aliases. When you edit a plugin that uses them, move each one to `addHook`. The Renamed hooks table in Hooks gives the new name for each old name.

## Create the project

Use an absolute path on the daemon machine. `init` writes files but does not install packages.

```bash
paseo plugin init /absolute/path/to/my-plugin
# Or add --server-only for a daemon-only plugin without client UI or React dependencies.
cd /absolute/path/to/my-plugin
npm install
```

The generated project contains:

```text
my-plugin/
  paseo-plugin.json
  OVERVIEW.md
  package.json
  tsconfig.json
  index.client.tsx
  index.server.ts
  client/greeting.tsx
  client/web.ts
  server/greeting.ts
  shared/greeting.ts
```

The manifest supplies the default installation ID and the supported Paseo versions:

```json
{ "id": "my-plugin", "requirements": { "paseo": ">=<minimum Paseo version>" } }
```

Keep `requirements.paseo` correct each time you create or edit a plugin:

- `init` writes `>=` followed by the version of the installed CLI. Keep that value. Do not replace it with a version from memory, an example, or this skill.
- Raise the minimum when you use an API from a newer release. The reference names the release for each newer API. Run `paseo --version` to check the installed version before you edit the range, and use the release that the reference names, not a guess.
- Add an upper bound when a later release breaks the plugin.
- A missing `requirements.paseo` means `<0.8.0`. Finish the [migration](https://paseo.sh/docs/plugins/migration.md) before you add `>=0.8.0`.

The daemon and each app check the range separately. Make sure that the daemon and the app both satisfy it.

Each runtime has its own entry. A plugin needs at least one entry.

| Path                             | Runtime                             |
| -------------------------------- | ----------------------------------- |
| `index.client.tsx` and `client/` | The Paseo app, once for each client |
| `index.server.ts` and `server/`  | A daemon subprocess                 |
| `shared/`                        | Both runtimes                       |

Paseo compiles each entry into its own bundle and rejects imports across the boundary:

- Client code cannot import `server/` or a `node:` module.
- Server code cannot import `client/`, React, or React Native.
- `shared/` holds Zod contracts and plain values only.
- Put every other code module in `client/`, `server/`, or `shared/`. A code module in the plugin root is a compile error.
- Import shared helpers such as `defineRpc` from `@getpaseo/plugin`, client contexts and hooks from `/client`, Paseo UI from `/client/ui`, and server contexts from `/server`.

These rules apply to type imports and to transitive imports too.

Each entry default-exports one function and returns cleanup:

```tsx
// index.client.tsx
import type { PluginClientContext } from "@getpaseo/plugin/client";

export default function contribute(client: PluginClientContext) {
  // Register client contributions here.
  return () => {};
}
```

```ts
// index.server.ts
import type { PluginServerContext } from "@getpaseo/plugin/server";

export default function contribute(server: PluginServerContext) {
  // Register handlers, hooks, and providers here.
  return () => {};
}
```

Cleanup can be async. Use it to release the timers, watchers, sockets, and subscriptions that your code created. When a plugin stops, Paseo runs the entry cleanup, removes the remaining registrations, and stops the subprocess.

## Write Client UI That Works on Every Platform

Load `references/client-ui.md` when building or editing screens, panels, views, themes, settings, or any client UI contribution.

## Daemon-Side Behavior, Hooks, and Trust

Load `references/daemon-and-hooks.md` when adding daemon-side behavior (tools, MCP servers, providers, RPC), hooking into agent/workspace operations, or configuring hosts and trust.

## Develop in a local folder

Develop a plugin in a folder that you own and install that folder by path. Paseo runs the plugin from that folder, and `paseo plugin reload <id>` loads your edits.

Do not edit, build, or commit inside the installation of a Git, npm, or registry plugin. That folder is managed storage in the `plugins/` directory of the daemon home. `paseo plugin update` replaces it, and `paseo plugin remove` deletes it, with every edit and commit inside it.

Before you edit an installed plugin, run `paseo plugin ls <id>` and read the SOURCE column. A `git:`, `npm:`, or registry source such as `<registry host>/owner/slug` is a managed installation. The DIRECTORY column shows its managed folder.

To develop a plugin that is installed from Git, npm, or the registry:

1. Clone the source repository of the plugin into a folder outside the daemon home. For an npm plugin, find the repository in its `package.json`.
2. If SOURCE ends with `:<path>`, use that subfolder of the clone as the plugin folder.
3. If the managed folder has edits or commits, move them into the plugin folder.
4. In the plugin folder, install the dependencies and run the `build` commands from `paseo-plugin.json`. Paseo runs `build` only for managed installations.
5. Ask the user before you remove the managed installation. `paseo plugin remove <id>` also deletes the saved settings of the plugin.
6. Run `paseo plugin remove <id>`.
7. Run `paseo plugin install /absolute/path/to/plugin-folder --id <id>` to keep the runtime ID.
8. Edit the plugin folder. After each change, run its `build` commands if the change needs them, then run `paseo plugin reload <id>`.

## Install, reload, and debug

Typecheck the plugin before each install or reload:

```bash
npm run typecheck
paseo plugin install /absolute/path/to/plugin
paseo plugin install /absolute/path/to/plugin --id another-runtime-id
paseo plugin install acme/review
paseo plugin install npm:@acme/paseo-review@1.2.0
paseo plugin install github:owner/repository --ref main
paseo plugin ls
paseo plugin reload my-plugin
paseo plugin logs my-plugin
paseo plugin update my-plugin
paseo plugin disable my-plugin
paseo plugin enable my-plugin
paseo plugin remove my-plugin
```

- `install` and `add` are aliases. A bare `owner/slug` installs from the plugin registry.
- Put `--host <url>` before a command to manage a daemon other than the CLI default.
- Source edits need `paseo plugin reload <id>`. A change to the global switch needs `paseo reload`.
- Do not restart the daemon to load changes. A restart can stop the agent that does the work.
- A failed reload stays failed. Read the load error in `paseo plugin ls` and the output in `paseo plugin logs <id>`, fix the source, typecheck, and reload again.
- `paseo plugin logs <id>` shows the recent stdout and stderr of the subprocess, including initialization, handler, cleanup, and crash output. Settings > Plugins > Logs shows the same output.
- `remove` keeps a local folder and deletes a managed installation.
- Most plugins do not need `build`. Declare it in `paseo-plugin.json` only when the plugin must install a dependency or generate files after acquisition. Paseo skips npm lifecycle scripts, so an npm plugin that generates files declares `build` too. Reference: CLI reference describes the format, and Publishing > Plugins with a build step describes the npm rules.

## Publish

Load `references/publishing.md` when publishing to npm/Git, writing `OVERVIEW.md`, or preparing localized screenshots for `paseo-plugin.json`.

## Verify the outcome

After each change:

1. Run `npm run typecheck`.
2. Install or reload the exact runtime ID.
3. Run `paseo plugin ls` and make sure that the plugin is `running` with no error.
4. Find the contribution on the intended host. Open the Command Center with Cmd+K on macOS or Ctrl+K on Windows and Linux. Type `/` in the composer to see slash commands. For a sidebar view, select it in Settings > Sidebar.
5. For timeline work, run an agent turn that produces the source item and watch it while it streams.
6. For UI work, check a wide desktop window and a compact window, and switch to a dark theme.
7. Use the changed action, RPC, or hook, and check its error state.

If it fails, find the symptom:

| Symptom                                                  | Check                                                                                                                                                            |
| -------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A sidebar item is missing                                | The host, the `running` status, Settings > Sidebar, and whether the component throws. A `SidebarRow` with an unknown Lucide name throws.                         |
| A sidebar view does not show                             | The user must select it in Settings > Sidebar. Installation does not select it.                                                                                  |
| A client module is not available                         | Client bundles can import only `@getpaseo/plugin`, its `/client` and `/client/ui` entries, `react`, `react-native`, `@tanstack/react-query`, and `zod`.          |
| An RPC rejects                                           | The input or output failed its Zod schema, or the handler threw. Read `paseo plugin logs <id>`.                                                                  |
| A hook fails an operation                                | The handler threw, returned invalid data, or ran longer than 30 seconds. Read `paseo plugin logs <id>`.                                                          |
| The UI shows old code                                    | The source changed without `paseo plugin reload <id>`.                                                                                                           |
| A timeline item shows "Plugin timeline item unavailable" | No renderer matches its `kind` and `version`, the renderer schema rejected `data`, or the plugin is not running on that host.                                    |
| A transformer has no effect                              | `query.itemType` does not match the source item, the transform returned `undefined`, or it threw. The app console shows `[Plugins] Timeline transformer failed`. |
| A slash command is not offered                           | Its name collides with a built-in or another plugin, its context is `agent` in a draft, or the composer has attachments.                                         |
| A client registration is "not a function"                | The app is older than the API. Update the app, or raise `requirements.paseo`.                                                                                    |
