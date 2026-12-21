# Paseo Plugin Client UI

## Write client UI that works on every platform

Client code runs on desktop, in browsers, and on iOS and Android. A component that works in the browser and crashes on a phone is the most common plugin bug.

- Use React Native primitives: `View`, `Text`, `Pressable`, `ScrollView`, and `TextInput`.
- Do not use HTML elements, `className`, CSS strings, `onClick`, or DOM globals.
- Do not add `"DOM"` to `tsconfig.json` or write `/// <reference lib="dom" />`. Put DOM code only in `client/web.ts`, gate each export on `Platform.OS === "web"`, and give native a fallback or a no-op.
- Take every color from `theme.colors` and scale typography from `theme.fontSize` (`sm`, `base`, `lg`, `xl`, `"2xl"`, `"3xl"`, `"4xl"`, `content`, `code`) with numeric fallbacks such as `theme.fontSize?.base ?? 14` for older apps. Text without a color is black and cannot be read in dark themes. Use `foreground` for text, `foregroundMuted` for labels, and `surface0` for the root view.
- Use `layout.compact` for padding and stacking. It is true on phones and narrow windows.
- Set `icon` fields to a [Lucide](https://lucide.dev/icons/) name, an inline `{ svg }`, or a component. Use `<ProviderIcon />` and `<ProjectIcon />` from `@getpaseo/plugin/client/ui` for host provider or project icons. Do not import `lucide-react-native` or `react-native-svg`.

Before you report a plugin done, run this audit on `client/`. A hit outside `client/web.ts` is a bug.

```bash
rg -n "document\.|window\.|localStorage|navigator\.|<(div|span|p|a|button|input|textarea|select|option|form|label|img|svg|path|canvas|video|audio|ul|ol|li|h[1-6]|table|thead|tbody|tr|td|th|section|article|header|footer|main|nav|aside|pre|code|strong|em|br|hr)[ />]|</[a-z]+>|className=|onClick=" client/
```

Read and change data through the API that owns it:

- Read cached workspace and agent state with `useWorkspace(id, selector)` and `useAgent(id, selector)`. Select only the fields you render. Do not add an RPC to find the active workspace or agent.
- Use `usePaseo()` for normal Paseo operations on projects, workspaces, agents, terminals, providers, and daemon configuration. It is the plugin's one client for the selected host. Do not create another client, and release the subscriptions that you open.
- To wake or message an agent without interrupting an active turn, call `paseo.agents.ref(agentId).send(message, { activeTurnBehavior: "queue" })`. Without `activeTurnBehavior`, non-agent callers such as plugins default to `"interrupt"`. Older hosts without non-agent queue support reject `{ activeTurnBehavior: "queue" }` even when the agent is idle.
- Use a plugin RPC only for work that Paseo does not do: vendor APIs, credentials, local files, and shell commands.
- To show an agent's conversation inside plugin UI, render `<AgentChat agentId={id} />` from `/client/ui`. Do not redraw the timeline from fetched timeline items. Pass `composer={{ controls: "none" }}` for a plain message box or `composer={false}` for no composer. Check `typeof AgentChat === "function"` and fall back to `navigation.openAgent` in older apps. See Reference > Agent chat.
- Use TanStack Query for request state, caching, and mutations.

### Add a workspace panel

A workspace panel opens as a tab beside agents, terminals, and files. This plugin also adds a Command Center item that opens it:

```tsx
// index.client.tsx
import {
  type PluginClientContext,
  type PluginWorkspacePanelProps,
  useWorkspace,
} from "@getpaseo/plugin/client";
import { useEffect, useMemo } from "react";
import { Text, View } from "react-native";

function Overview({ theme, layout, workspaceId, tab }: PluginWorkspacePanelProps) {
  const name = useWorkspace(workspaceId, (workspace) => workspace.name);
  useEffect(() => {
    tab.setTitle(name ? `Overview: ${name}` : null);
  }, [name, tab]);
  const styles = useMemo(
    () => ({
      screen: {
        flex: 1,
        padding: layout.compact ? 16 : 24,
        backgroundColor: theme.colors.surface0,
      },
      title: {
        color: theme.colors.foreground,
        fontSize: theme.fontSize?.xl ?? (layout.compact ? 20 : 24),
      },
    }),
    [theme, layout.compact],
  );
  return (
    <View style={styles.screen}>
      <Text style={styles.title}>{name}</Text>
    </View>
  );
}

export default function contribute(client: PluginClientContext) {
  client.addWorkspacePanel({
    id: "overview",
    title: "Workspace overview",
    icon: "PanelsTopLeft",
    Component: Overview,
  });
  client.addCommandCenterItem({
    id: "open-overview",
    title: "Open workspace overview",
    icon: "PanelsTopLeft",
    context: "workspace",
    onSelect({ workspaceLayout }) {
      workspaceLayout.open({ panelId: "overview" });
    },
  });
  return () => {};
}
```

Register a panel that belongs to one agent with `addAgentPanel`, and read `params.agentId` in it. `addWorkspacePanel`, `addAgentPanel`, and `addFilePanel` also accept optional `minWidth` (positive finite px) as a minimum width when active in desktop Explorer, ignored on mobile overlays and capped so the main workspace keeps >= 360px. Panels receive `tab` (`id`, `setModified`, `setTitle`, `state`, `setState`). `tab` is a new object when the value of `tab.state` changes, but `setModified`, `setTitle`, and `setState` keep their identity, so destructure them (`const { setTitle } = tab`) and use them as effect dependencies. Call `tab.setTitle(title)` to override the tab's title while mounted, and `tab.setTitle(null)` to restore the static `title`. Every panel (`PluginWorkspacePanelProps`, `PluginAgentPanelProps`, and `PluginFilePanelProps`) also receives `openScreen({ screenId, params })` to open one of this plugin's screens on that host (check `typeof openScreen === "function"` or set `requirements.app` from Reference if older apps may run the plugin). Command Center callbacks receive `paseo`, `rpc`, `openScreen`, and, in workspace and agent context, `workspaceLayout`, which opens and arranges panes and tabs (Reference > Workspace layout; it names the release that added it).

Pass optional `params` (a Zod schema for flat `string | number | undefined` values) and `identity(params)` when a panel accepts caller-sent inputs or opens multiple keyed tabs:

```tsx
// client/pr-panel.tsx
import type { PluginClientContext, PluginWorkspacePanelProps } from "@getpaseo/plugin/client";
import { Text, View } from "react-native";
import { z } from "zod";

const prParams = z.object({
  prNumber: z.number(),
  commentId: z.string().optional(),
});

function PrPanel({ params, revision, theme }: PluginWorkspacePanelProps<z.infer<typeof prParams>>) {
  return (
    <View style={{ flex: 1, backgroundColor: theme.colors.surface0 }}>
      <Text style={{ color: theme.colors.foreground }}>
        PR #{params.prNumber} ({params.commentId ?? "top"}, rev {revision})
      </Text>
    </View>
  );
}

export function registerPrPanel(client: PluginClientContext) {
  client.addWorkspacePanel({
    id: "pr",
    title: "PR",
    icon: "GitPullRequest",
    params: prParams,
    identity: (p) => String(p.prNumber),
    Component: PrPanel,
  });
}
```

Omit `identity` to keep one tab per workspace (or per `agentId` on `addAgentPanel`) and update its `params` + bump `revision` in place while preserving `tab.state`; provide `identity` to keep one tab per key while any omitted param acts as a retargeting hint. Panels whose `params` schema rejects `{}` are hidden from parameterless UI tab launchers.

### Add a screen and a sidebar item

A sidebar item is a component. It renders one or more `SidebarRow`s and decides what a press does:

```tsx
// index.client.tsx
import type {
  PluginClientContext,
  PluginScreenProps,
  PluginSidebarItemProps,
} from "@getpaseo/plugin/client";
import { SidebarRow } from "@getpaseo/plugin/client/ui";
import { useState } from "react";
import { Pressable, Text, View } from "react-native";

function Counter({ theme, layout }: PluginScreenProps) {
  const [count, setCount] = useState(0);
  return (
    <View
      style={{ flex: 1, padding: layout.compact ? 16 : 24, backgroundColor: theme.colors.surface0 }}
    >
      <Pressable
        accessibilityRole="button"
        accessibilityLabel={`Increment counter, currently ${count}`}
        onPress={() => setCount((value) => value + 1)}
      >
        <Text style={{ color: theme.colors.foreground }}>Count: {count}</Text>
      </Pressable>
    </View>
  );
}

function CounterItem({ currentScreen, openScreen }: PluginSidebarItemProps) {
  return (
    <SidebarRow
      icon="ListPlus"
      active={currentScreen?.screenId === "main"}
      onPress={() => openScreen({ screenId: "main" })}
    />
  );
}

export default function contribute(client: PluginClientContext) {
  client.addScreen({ id: "main", title: "Counter", Component: Counter });
  client.addSidebarHeaderItem({ id: "main", title: "Counter", Component: CounterItem });
  return () => {};
}
```

Call `openPopover(Content)` from an item to open a popover instead of a screen. Popovers give your component a raw bounded canvas with no host scroll wrapper or outer padding (`minWidth: 280`, `maxWidth: 420`, `maxHeight: 440` on wide layouts; a bottom sheet capped at 80% height with host bottom safe-area clearance on compact layouts). Supply your own padding, and wrap scrollable bodies in `<ScrollView>` or `<FlatList>` from `@getpaseo/plugin/client/ui` (for example `<View style={{ flex: 1, minHeight: 0 }}><Header /><ScrollView style={{ flex: 1 }}>...</ScrollView><Footer /></View>`) so one layout works identically in desktop popovers and mobile bottom sheets. Screens (`PluginScreenProps`) also receive `openScreen({ screenId, params })` to navigate to another screen of the same plugin (check `typeof openScreen === "function"` or set `requirements.app` from Reference if older apps may run the plugin). Paseo owns the route, the header, the host picker, and the error boundary of a screen.

### Add a composer control

A composer item renders in the composer of a running agent, of a draft agent, and of the New workspace screen. `useComposer()` returns the composer that the item sits in:

```tsx
// index.client.tsx
import { type PluginClientContext, useComposer } from "@getpaseo/plugin/client";
import { Action, Toggle } from "@getpaseo/plugin/client/ui";

function ReviewFlag() {
  const composer = useComposer();
  return (
    <Toggle
      title="Needs review"
      icon="Flag"
      value={composer.agent.metadata["review.needsReview"] === true}
      onValueChange={({ value }) =>
        composer.setMetadata({ "review.needsReview": value ? true : null })
      }
    />
  );
}

function Checklist() {
  const composer = useComposer();
  return (
    <Action
      title="Insert checklist"
      icon="ListChecks"
      onPress={async () => {
        composer.insertText("- [ ] Tests\n- [ ] Docs\n");
        await composer.focus();
      }}
    />
  );
}

export default function contribute(client: PluginClientContext) {
  client.addComposerItem({ id: "review-flag", Component: ReviewFlag });
  client.addComposerItem({ id: "checklist", Component: Checklist });
  return () => {};
}
```

Paseo places each control inline when the composer has room, and in the overflow sheet when it does not. On a phone, controls are always in the sheet. Keep effects in an item safe to run twice, because the sheet mounts a second instance. To reach a composer from outside it, call `useComposers({ agentId })`, `useComposers({ focused: true })`, or `client.composers(selector)`.

### Add a composer pill

`addComposerPillItem` mounts a component above the composer for each visible agent tab. Render `ComposerPill` from `@getpaseo/plugin/client/ui`, or return `null` when there is nothing to show. The popover that `openPopover` opens receives the pill's `workspaceId` and `agentId` as props (`PluginComposerPillPopoverProps`), so it needs no wrapper component to forward them. Older apps pass neither ID, so raise the app minimum to the release that adds them when the popover reads them (`requirements.app` if the manifest has it, otherwise `requirements.paseo`):

```tsx
// index.client.tsx
import type {
  PluginClientContext,
  PluginComposerPillItemProps,
  PluginComposerPillPopoverProps,
} from "@getpaseo/plugin/client";
import { ComposerPill } from "@getpaseo/plugin/client/ui";
import { Text, View } from "react-native";

function StatusPopover({ theme, agentId }: PluginComposerPillPopoverProps) {
  return (
    <View style={{ padding: 12 }}>
      <Text style={{ color: theme.colors.foreground }}>Checks passing for {agentId}</Text>
    </View>
  );
}

function StatusPill({ openPopover }: PluginComposerPillItemProps) {
  return <ComposerPill icon="Scan" label="Checks" onPress={() => openPopover(StatusPopover)} />;
}

export default function contribute(client: PluginClientContext) {
  return client.addComposerPillItem({ id: "checks", title: "Checks", Component: StatusPill });
}
```

### Add a chat footer item

`addChatFooterItem` mounts a component at the bottom of each interactive scrolling chat on the plugin's host, before Paseo's turn status row and permission cards. It hands your component a raw bounded canvas at the chat column width with no imposed horizontal padding or card chrome. Return `null` when there is nothing to show.

```tsx
// index.client.tsx
import {
  useAgent,
  type PluginChatFooterItemProps,
  type PluginClientContext,
  type PluginScreenProps,
} from "@getpaseo/plugin/client";
import { Pressable, Text, View } from "react-native";

function DetailsScreen({ theme, params }: PluginScreenProps) {
  return (
    <View style={{ flex: 1, padding: 24, backgroundColor: theme.colors.surface0 }}>
      <Text style={{ color: theme.colors.foreground }}>Agent {params.agentId ?? "unknown"}</Text>
    </View>
  );
}

function StatusFooter({ agentId, theme, openScreen }: PluginChatFooterItemProps) {
  const status = useAgent(agentId, (agent) => agent.status);
  if (status !== "running") return null;
  return (
    <View
      style={{ marginTop: 8, padding: 12, borderRadius: 8, backgroundColor: theme.colors.surface1 }}
    >
      <Pressable onPress={() => openScreen({ screenId: "details", params: { agentId } })}>
        <Text style={{ color: theme.colors.foreground }}>Agent is running</Text>
      </Pressable>
    </View>
  );
}

export default function contribute(client: PluginClientContext) {
  const stopScreen = client.addScreen({
    id: "details",
    title: "Agent details",
    Component: DetailsScreen,
  });
  if (!client.addChatFooterItem) return stopScreen;
  const stopFooter = client.addChatFooterItem({ id: "status", Component: StatusFooter });
  return () => {
    stopFooter();
    stopScreen();
  };
}
```

### Control a plugin sidebar view

`client.sidebarView` scopes `isActive`, `select`, `selectDefault`, `toggle`, and `subscribe` strictly to the views registered by this plugin plus `"default"`. Registering a view with `addSidebarView` never activates it automatically.

```ts
// index.client.tsx
import type { PluginClientContext } from "@getpaseo/plugin/client";

export default function contribute(client: PluginClientContext) {
  const stopView = client.addSidebarView({
    id: "agents",
    title: "Agents",
    Component: () => null,
  });
  const stopSub = client.sidebarView.subscribe(() => {
    void client.sidebarView.isActive("agents");
  });
  const stopCommand = client.addCommandCenterItem({
    id: "toggle-agents-view",
    title: "Toggle agents view",
    icon: "PanelLeft",
    context: "global",
    async onSelect() {
      await client.sidebarView.toggle("agents");
    },
  });
  return () => {
    stopCommand();
    stopSub();
    stopView();
  };
}
```

