# Current capabilities — 2.2.1

Only **Codex, Claude Code, OpenCode and Freebuff** are supported. The interface has two
primary views, Progress and Usage. Permission review appears only for an actual
pending supported request. A gear opens user-requested provider setup; there is no general diagnostics screen.

| Capability | Codex | Claude Code | OpenCode | Freebuff |
| --- | --- | --- | --- | --- |
| Concurrent monitoring | Incremental JSONL | Incremental JSONL / optional hooks | Legacy and new Desktop v2 SQLite | Freebuff Desktop thread SQLite (read-only) and device-operation JSON |
| Tool activity | Calls/results | Tool IDs/results | Old part records, new inline content / session_part | Message tool parts; recent local device operations |
| Completion | Explicit turn events | end_turn / Stop | Legacy finish/error and v2 idle outcome | Turn state/outcome and attention reason; cloud metadata recency |
| Interactive approval | Opt-in PermissionRequest hook | Opt-in PermissionRequest hook | In OpenCode | In Freebuff |
| Account quota | Official account/rateLimits/read; live read previously succeeded | Official statusLine rate_limits, explicit local collector | Native CLI experimental.usage.limits; Go windows and global monthly budgets | **Unlimited** snapshot; daily hours, wallet and per-model limits stay in Freebuff |

All providers have automated monitoring fixtures. Claude quota collection also has
a real subprocess/private-socket fixture and non-destructive installer tests. A read-only probe detected the
installed OpenCode Desktop 2.2.5 v2 schema alongside legacy storage. The real local
Freebuff database was read read-only during development; cloud-thread attribution
and limits remain heuristic because Freebuff does not link device operations to a
thread or store account limits in local files. Native DynamicLake rendering and real Codex and Claude approval prompts still need a trusted installed host.

## Views

**Progress** shows the selected agent, its task and current action alongside recent
steps. **Components** shows a compact grid of enabled agent logos and remaining
usage when no task is active: 2×2 for four agents, 2+1 for three and one row for
two or one.

**Usage** presents only enabled agents, with actual agent images in their centers,
provider names and authentic `% left` values. All enabled rings share one row,
including all four rings in both the 5-hour and weekly windows. With no agents
enabled, the view explains how to turn one on. Ring arc length means
remaining quota, not used quota. A faint empty track plus Unavailable means no
supported quota data, not zero usage. Available Codex/Claude 5-hour/weekly windows can be
switched; tap a ring for its source, freshness and reset. Stale values are marked.
Freebuff shows a full ring and **Unlimited**; its detail view explains that daily
hours and per-model limits are managed in Freebuff under **Settings → Billing**
and links to the official limit guide. Quota monitoring remains configurable. Codex uses its own authorized CLI login;
Claude supplies documented local rate-limit fields without plugin credential access.

**Collapsed and side capsule** always contain the selected agent image, regardless
of the obsolete saved showAgentLogos value. Only one session is published to avoid
a cluster of competing activities. All sessions remain tracked; use the small
previous/next controls in Progress to change selection. Approval/error attention
has priority; the ordinary selection stays stable. With no work, no idle activity
is published. Completion/error/permission indicators and notifications remain.

**Glance/Sneak Peek** keep the same agent identity and concise operation summary.
The host owns background/glass, corners, adaptive sizing, text and native controls.
Unsupported arbitrary card backgrounds are not invented in the JSON payload.

## Runtime and privacy

File names are shown by default for the requested task view and can be hidden;
existing saved privacy choices remain authoritative. Project/task names can be
hidden. No prompts, responses, credentials or terminal output appear in normal UI.
Optional permission review shows the bounded exact tool input locally.

The four **Show Claude activity**, **Show Codex activity**, **Show OpenCode activity**
and **Show Freebuff activity** switches exclude a disabled agent from monitoring,
quota reads, setup, approvals, callbacks and published payloads; the host's own
Codex and Claude monitoring gates still apply. Freebuff cloud threads have no
local run-status field; the plugin derives **Working** from a pending local
tool operation, recent tool activity and new prompts, then returns to idle.

Per file provider: at most 64 recent sessions, eight retained steps, bounded head /
tail reads and incremental append processing. OpenCode supports up to eight local
channel databases, read-only connections closed after use, WAL-aware cache keys,
a query deadline, 64 sessions and twelve recent messages per session. Migration
rows are suppressed when the same ID exists in v2. Session/metadata edits cannot
revive old completed work. Discovery is ten seconds; polling one second active /
three seconds idle. Sparse long-running work can age out; freshness is adjustable.
Hook queues and pending decisions remain bounded, transient and current-user-only.

OpenCode Desktop channel databases matching `opencode*.db` are discovered under
`$XDG_DATA_HOME/opencode` or `~/.local/share/opencode`. Set `OPENCODE_DB` to
override discovery with a specific database.

Freebuff Desktop databases are discovered under
`~/.config/freebuff-desktop/projects/*/desktop-v2.db`. Set `FREEBUFF_HOME` to
change the Freebuff config root or `FREEBUFF_DB` to read one database. Connections
are read-only with a query deadline and WAL-aware cache keys; up to 64 recent
open threads and the latest 32 device operations within ten minutes are read,
with eight steps retained. Freebuff has no hook installer and needs no sign-in.
Cloud threads have no local messages; the newest changed file that exists under a
cloud thread's `project_path` selects it for recent device activity, with the
most recently updated cloud thread as fallback. Device operations are global, so
command-only activity has no project hint.

Freebuff setup only opens the app or its public limit guide. Source/asset
distribution terms and Market acceptance are not inferred from automated tests.
See RESEARCH.md and RELEASING.md for evidence.

## beta.3 feedback changes

Immediate cached-state publication handles navigation/window clicks independently
of provider polling. Lake content has 16-point extra side insets and operation
details an additional 12 points; Glance uses eight. Setup has provider cards, a
review step for Claude edits, connection checks and source/help links. Native
settings have nine core rows and one notification toggle; legacy option values
remain readable. Codex never advertises fictitious hook setup.

OpenCode usage delegates to its own current CLI and experimental API, with an
independent bounded worker. Go windows are percentages already normalized by
OpenCode; monthly Console budgets are labeled as budgets. Free daily counters and
per-model budgets are not turned into one invented quota. The live CLI probe
returned a valid envelope with null data, so populated Go windows remain fixture-
tested rather than live-confirmed. Provider/Console context and an eligible account
are necessary; see SETUP.md for precise setup and limitations.
