# Validation

## 2.2.1 checks

- `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests`: **113 tests
  passed**, including one-row large Usage layout for all four and fewer agents in
  both windows, unchanged Glance layout, and Freebuff tests for pending versus
  pruned `.started` markers, a still-running 250-second command, expired
  abandoned markers, recent prompts, activity grace expiry, preferring explicit
  project hints and no longer marking recent metadata on idle threads as working.
- A live read-only probe against the installed Freebuff data confirmed that old
  `.json` results are pruned while `.started` markers remain, and that cloud
  `updated_at` does not update during local tool calls. The adapter reported the
  currently running operation as **Running tool** and kept unrelated cloud
  threads idle.
- The packaged release build and ZIP smoke test were rerun for 2.2.1 on both
  binary slices.

## 2.2.0 checks

- `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests`: **108 tests
  passed**, including per-agent switch/default checks, registry/usage/callback
  exclusion, disabled-provider setup filtering, dynamic Usage and Glance layouts
  for four, three, two, one and zero agents, 2×2 layout in the 5-hour and weekly
  windows, and the no-agents state.
- `python3 AIAgents.dynamiclakeplugin/ai-agents-monitor.py --check` with a
  temporary settings file read the real local metadata read-only: all agents on
  reported 4 Freebuff sessions; **Show Freebuff activity** off reported 0; all four
  switches off reported 0; Freebuff only reported 4. No private data was printed.
- The packaged release build and ZIP smoke test were rerun for 2.2.0, including
  the settings-file Freebuff on/off check and both binary slices.

## 2.1.0 checks

- `python3 -m unittest discover -s tests`: **104 tests passed**, including new
  Freebuff fixtures for local and cloud threads, private tool steps, outcomes,
  attention, project-hint attribution, missing databases, the **Unlimited**
  usage tile, setup cards, callbacks and the **Freebuff monitoring** switch.
- `python3 AIAgents.dynamiclakeplugin/ai-agents-monitor.py --check` read the real
  local Freebuff database read-only and printed provider counts only.
- The packaged release build and ZIP smoke test were not rerun for 2.1.0; the
  release builder and smoke test assertions were updated for four providers and
  a synthetic Freebuff database.

## 2.0.2 release checks

The release builder runs the source test suite and launches the executable from
the ZIP after extracting it with macOS. Tests use a clean environment, unavailable
PATH and deliberately invalid Python environment variables. They exercise both
binary slices (Intel via Rosetta on Apple Silicon), a real OpenCode SQLite
fixture, settings and hook replacement in temporary provider folders, Claude
activity and quota messages, Claude and Codex permission responses and native
fallback when the bridge is offline. A simulated DynamicLake host checks logos,
concurrent sessions, the Usage callback, privacy, reconnect and clean shutdown.

These checks do not establish Market approval, execution on physical Intel
hardware, or rendering and provider behavior in a live DynamicLake installation.

## Historical validation — 6 November 2026

- `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -q`:
  **87 tests passed**, including all 12 retained/adapted regression cases.
- The packaged `agent_hook.py` stdin/stdout contract is tested through a real
  subprocess and private Unix socket: a decision returns documented Claude JSON.
  The original provider process is synthetic, not an actual Claude permission prompt.
- `./AIAgents.dynamiclakeplugin/ai-agents-monitor.py --check`: succeeded against
  available local metadata, printing provider counts only.
- `read_codex_quota()` against the installed Codex CLI: **2 actual validated quota
  windows returned**. No values/credentials/account identifiers printed or stored.
- A direct framed JSON probe of the installed DynamicLake Pro 2.0 returned
  `ok: false`, `Client is not trusted.` No trust protection was bypassed and no
  installed plugin/hook configuration was replaced.
- `python3 scripts/build_release.py`: validates manifest/version/size limits,
  compiles every bundled Python module, runs the unit suite, verifies ZIP integrity
  and executable mode, checks an extracted package with isolated provider roots,
  then launches the extracted monitor against a synthetic framed socket host.
  That smoke test checks two concurrently tracked sessions, one selected compact activity, a Usage callback
  and three logo-centered rings, privacy, reconnect restoration and graceful SIGTERM shutdown without package mutation.

Coverage includes missing/incompatible provider data, corrupt and split JSONL,
rotation/truncation, bounded large logs, independent sessions/expiry, known/unknown
tool results, OpenCode v2 idle outcomes, used/remaining/freshness quota semantics, failed IPC,
permission expiry/deny/allow/replay/mismatched session/cancellation/restart,
settings reload, preserved hooks/uninstall, feature gates, UI component budgets
and framed socket fragmentation/length bounds. A successful synthetic host test
is not proof of native visual rendering or real provider acceptance.

## Not established

Trusted DynamicLake installation and visual acceptance; real Claude hooks and statusLine quota input;
actual multi-agent outage/restart/liveness behavior; VoiceOver and keyboard checks;
notch/pill/light/dark UI; production battery/CPU measurements; Market review;
public source distribution terms. OpenCode event-stream and permission control,
ownership of unrelated Codex sessions are not implemented.

## beta.2 regression additions

The latest suite includes new OpenCode Desktop-only and mixed-migration schemas,
inline tool state, separate session_part records, old-session/new-message activity,
idle outcomes, channel database discovery and non-revival by metadata changes.
A read-only probe recognized the actual installed OpenCode 2.2.5 v2 tables.

UI tests require agent images even when old showAgentLogos is false, exactly three
remaining-quota tiles, no diagnostics navigation, component budgets and selective
ring asset refresh. Claude quota tests exercise official rate-limit fields versus
context utilization, missing/invalid/expired values, explicit non-destructive setup,
subprocess IPC, disabled collection and prevention of fake activity sessions.

No installed host or provider configuration was changed. Native rendering, actual
Claude quota/permission input and real running OpenCode jobs remain acceptance
checks rather than conclusions inferred from synthetic fixtures.

## beta.3 validation additions

Tests cover same-call cached view publication without provider polling, inner
padding, reduced native settings, setup preview/cancel/expiry/single-use confirm,
custom-display preservation and independent hook/usage removal. OpenCode quota
fixtures cover Go windows, epoch conversion, missing/free data, global versus
model-specific budgets, a real fixture CLI subprocess with fixed read-only argv,
independent workers and late-result discard when usage is disabled.

A separate installed-CLI probe called the native experimental.usage.limits
operation in standalone mode and received location/data with null data. No model
request was sent and no populated Go quota is claimed. The packaged smoke test
also requires a view response within 0.8 seconds, independent of the poll cycle.
User screenshots verify native beta.2 baseline rendering, not beta.3 placement or
setup acceptance. No setup was applied to the user’s real Claude configuration.
