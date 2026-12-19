"""Synthetic Freebuff Desktop fixtures only: local threads, cloud activity and limits."""
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import time
import unittest
from unittest.mock import patch

from test_v2 import legacy
from agent_models import AgentUsageSnapshot
from agent_presentation import Presentation
from agent_providers import FreebuffProvider
from agent_runtime import Controller
from agent_usage import UsageMonitor


SCHEMA = """
CREATE TABLE threads (
    id TEXT PRIMARY KEY,
    project_id TEXT,
    project_path TEXT,
    title TEXT,
    status TEXT NOT NULL DEFAULT 'open',
    harness_id TEXT,
    model TEXT,
    turn_state TEXT NOT NULL DEFAULT 'idle',
    queue_paused INTEGER NOT NULL DEFAULT 0,
    last_prompt_at INTEGER,
    last_turn_finished_at INTEGER,
    last_turn_outcome TEXT,
    attention_reason TEXT,
    attention_at INTEGER,
    turn_alive_at INTEGER,
    sidebar_archived_at INTEGER,
    execution_target TEXT,
    created_at INTEGER,
    updated_at INTEGER NOT NULL
);
CREATE TABLE messages (
    seq INTEGER PRIMARY KEY AUTOINCREMENT,
    thread_id TEXT NOT NULL,
    role TEXT NOT NULL,
    parts_json TEXT NOT NULL DEFAULT '[]',
    metrics_json TEXT NOT NULL DEFAULT '{}',
    ts INTEGER NOT NULL
);
"""


class FreebuffProviderTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.env = patch.dict(os.environ, {'FREEBUFF_HOME': self.tmp.name})
        self.env.start()
        os.environ.pop('FREEBUFF_DB', None)
        self.folder = self.root / 'projects' / 'Freebuff-Demo-11111111-2222-3333-4444-555555555555'
        self.folder.mkdir(parents=True)
        self.db = self.folder / 'desktop-v2.db'
        self.con = sqlite3.connect(self.db)
        self.con.executescript(SCHEMA)
        self.now = int(time.time() * 1000)
        self.ops = self.root / 'state.json.device-operations'
        self.ops.mkdir()

    def tearDown(self):
        self.con.close()
        self.env.stop()
        self.tmp.cleanup()

    def thread(self, thread_id='thread-1', **values):
        row = {
            'id': thread_id, 'project_path': '/tmp/Freebuff Demo', 'title': 'Fix the notch',
            'status': 'open', 'turn_state': 'idle', 'execution_target': 'local',
            'updated_at': self.now,
        }
        row.update(values)
        columns = ','.join(row)
        self.con.execute('INSERT INTO threads (' + columns + ') VALUES (' + ','.join('?' * len(row)) + ')', tuple(row.values()))
        self.con.commit()

    def message(self, thread_id, role, parts, ts):
        self.con.execute('INSERT INTO messages (thread_id,role,parts_json,metrics_json,ts) VALUES (?,?,?,?,?)',
                         (thread_id, role, json.dumps(parts), '{}', ts))
        self.con.commit()

    def operation(self, name, content, age):
        path = self.ops / name
        path.write_text(json.dumps(content))
        modified = time.time() - age
        os.utime(path, (modified, modified))
        return path

    def test_local_tool_steps_are_private_and_phase_is_tool(self):
        self.thread(turn_state='running', turn_alive_at=self.now)
        self.message('thread-1', 'user', [{'kind': 'text', 'text': 'secret prompt'}], self.now)
        self.message('thread-1', 'assistant', [
            {'kind': 'tool', 'id': 'call-1', 'toolName': 'read_file',
             'input': {'file_path': '/tmp/private/Secret.swift'}, 'status': 'running'}],
            self.now + 1)
        provider = FreebuffProvider(legacy)
        states = provider.sessions()
        self.assertEqual(len(states), 1)
        state = states[0]
        self.assertEqual((state.phase, state.detail), ('tool', 'Read Secret.swift'))
        self.assertEqual((state.task, state.project), ('Fix the notch', 'Freebuff Demo'))
        self.assertEqual([(s.label, s.status) for s in state.steps], [('Read Secret.swift', 'running')])
        wire = json.dumps(state.__dict__, default=str)
        self.assertNotIn('secret prompt', wire)
        self.assertNotIn('/tmp/private', wire)
        self.assertIn('SQLite read-only', provider.health)

    def test_outcomes_and_attention(self):
        for sid, values in {
            'done': {'last_turn_outcome': 'completed', 'last_turn_finished_at': self.now},
            'failed': {'last_turn_outcome': 'error', 'last_turn_finished_at': self.now},
            'question': {'attention_reason': 'question', 'attention_at': self.now},
            'stopped': {'last_turn_outcome': 'stopped', 'last_turn_finished_at': self.now},
        }.items():
            self.thread(sid, **values)
        states = {s.id: s for s in FreebuffProvider(legacy).sessions()}
        self.assertEqual(states['done'].phase, 'completed')
        self.assertEqual(states['failed'].phase, 'failed')
        self.assertEqual((states['question'].phase, states['question'].detail), ('permission', 'Waiting for input'))
        self.assertEqual(states['stopped'].phase, 'paused')
        self.assertTrue(states['done'].visible())
        self.assertTrue(states['failed'].visible())
        self.assertFalse(states['stopped'].visible())

    def test_cloud_thread_uses_recent_device_activity_without_command_text(self):
        self.thread('cloud-1', title='New chat', execution_target='cloud')
        self.operation('edit.json', {'kind': 'value', 'value': [{'type': 'json', 'value': {
            'file': 'Sources/App.swift', 'message': 'String replace applied successfully.'}}],
            'changes': [{'path': 'Sources/App.swift', 'status': 'modified', 'adds': 3, 'dels': 1}]}, 3)
        self.operation('build.json', {'kind': 'value', 'value': [{'type': 'json', 'value': {
            'command': 'swift build', 'stdout': 'secret output', 'exitCode': 0}}]}, 2)
        started = self.ops / 'running.started'
        started.write_text('digest')
        modified = time.time() - 1
        os.utime(started, (modified, modified))
        states = FreebuffProvider(legacy).sessions()
        self.assertEqual(len(states), 1)
        state = states[0]
        self.assertEqual((state.phase, state.detail), ('tool', 'Running tool'))
        self.assertEqual(state.task, '')
        self.assertEqual([(s.label, s.status) for s in state.steps],
                         [('Edit App.swift', 'completed'), ('Run command', 'completed'), ('Running tool', 'running')])
        self.assertEqual((state.steps[0].additions, state.steps[0].deletions), (3, 1))
        wire = json.dumps(state.__dict__, default=str)
        self.assertNotIn('swift build', wire)
        self.assertNotIn('secret output', wire)

    def test_recent_cloud_metadata_without_prompt_or_activity_is_idle(self):
        self.thread('cloud-1', execution_target='cloud', updated_at=self.now)
        state = FreebuffProvider(legacy).sessions()[0]
        self.assertEqual((state.phase, state.detail), ('paused', 'Idle'))
        self.assertFalse(state.visible())

    def test_recent_cloud_prompt_is_working_without_marking_other_threads(self):
        self.thread('cloud-prompt', execution_target='cloud', last_prompt_at=self.now,
                    updated_at=self.now - 10_000)
        self.thread('cloud-empty', execution_target='cloud', updated_at=self.now)
        states = {s.id: s for s in FreebuffProvider(legacy).sessions()}
        self.assertEqual((states['cloud-prompt'].phase, states['cloud-prompt'].detail),
                         ('running', 'Working'))
        self.assertTrue(states['cloud-prompt'].visible())
        self.assertEqual((states['cloud-empty'].phase, states['cloud-empty'].detail), ('paused', 'Idle'))

    def test_pending_started_marker_is_running_tool(self):
        self.thread('cloud-1', execution_target='cloud', last_prompt_at=self.now - 400_000,
                    updated_at=self.now - 400_000)
        started = self.ops / 'active.started'
        started.write_text('x' * 64)
        # A 250-second command is still valid; Freebuff allows up to 300 seconds.
        modified = time.time() - 250
        os.utime(started, (modified, modified))
        provider = FreebuffProvider(legacy)
        steps, latest, running, hints = provider.device_activity()
        self.assertTrue(running)
        state = provider.sessions()[0]
        self.assertEqual((state.phase, state.detail), ('tool', 'Running tool'))
        self.assertEqual([(s.label, s.status) for s in steps], [('Running tool', 'running')])

    def test_pruned_result_markers_do_not_keep_cloud_working(self):
        self.thread('cloud-1', execution_target='cloud', last_prompt_at=self.now,
                    updated_at=self.now)
        old = self.ops / 'pruned.started'
        old.write_text('x' * 64)
        modified = time.time() - 30
        os.utime(old, (modified, modified))
        self.operation('recent.json', {'kind': 'value', 'value': [{'type': 'json', 'value': {
            'command': 'true', 'stdout': '', 'exitCode': 0}}]}, 2)
        started = self.ops / 'recent.started'
        started.write_text('x' * 64)
        modified = time.time() - 3
        os.utime(started, (modified, modified))
        provider = FreebuffProvider(legacy)
        steps, latest, running, hints = provider.device_activity()
        self.assertFalse(running)
        self.assertEqual([(s.label, s.status) for s in steps], [('Run command', 'completed')])
        state = provider.sessions()[0]
        self.assertEqual((state.phase, state.detail), ('running', 'Working'))

    def test_abandoned_started_marker_expires(self):
        self.thread('cloud-1', execution_target='cloud', last_prompt_at=self.now - 300_000,
                    updated_at=self.now - 300_000)
        started = self.ops / 'stuck.started'
        started.write_text('x' * 64)
        modified = time.time() - FreebuffProvider.OPERATION_TIMEOUT - 5
        os.utime(started, (modified, modified))
        provider = FreebuffProvider(legacy)
        steps, latest, running, hints = provider.device_activity()
        self.assertFalse(running)
        self.assertEqual(steps, [])
        state = provider.sessions()[0]
        self.assertEqual((state.phase, state.detail), ('paused', 'Idle'))

    def test_cloud_activity_grace_expires(self):
        self.thread('cloud-1', execution_target='cloud', last_prompt_at=self.now - 900_000,
                    updated_at=self.now - 900_000)
        self.operation('old.json', {'kind': 'value', 'value': [{'type': 'json', 'value': {
            'command': 'true', 'stdout': '', 'exitCode': 0}}]},
            FreebuffProvider.ACTIVITY_GRACE + 5)
        state = FreebuffProvider(legacy).sessions()[0]
        self.assertEqual((state.phase, state.detail), ('paused', 'Idle'))

    def test_newest_changed_file_selects_matching_cloud_project(self):
        root_a = self.root / 'project-a'
        root_b = self.root / 'project-b'
        (root_a / 'src').mkdir(parents=True)
        (root_a / 'src' / 'App.swift').write_text('// file')
        root_b.mkdir()
        self.thread('cloud-a', execution_target='cloud', updated_at=self.now - 40_000, project_path=str(root_a))
        self.thread('cloud-b', execution_target='cloud', updated_at=self.now, project_path=str(root_b))
        self.operation('edit.json', {'kind': 'value', 'value': [],
            'changes': [{'path': 'src/App.swift', 'status': 'modified', 'adds': 1, 'dels': 0}]}, 2)
        states = {s.id: s for s in FreebuffProvider(legacy).sessions()}
        self.assertEqual((states['cloud-a'].phase, states['cloud-a'].detail), ('running', 'Working'))
        self.assertEqual(states['cloud-a'].steps[-1].label, 'Edit App.swift')
        self.assertEqual((states['cloud-b'].phase, states['cloud-b'].detail), ('paused', 'Idle'))

    def test_missing_database_is_isolated(self):
        self.db.unlink()
        provider = FreebuffProvider(legacy)
        self.assertEqual(provider.sessions(), [])
        self.assertEqual(provider.health, 'No local database')


class FreebuffUsageAndSetupTests(unittest.TestCase):
    def quota(self):
        return AgentUsageSnapshot('freebuff', 'Session', None, None, time.time(),
                                  'Freebuff · unlimited messages per session', 'Freebuff', unlimited=True)

    def test_unlimited_snapshot_and_tile(self):
        quota = self.quota()
        self.assertEqual(quota.remaining_percent, 100)
        self.assertFalse(quota.stale)
        presentation = Presentation(legacy)
        self.assertIs(presentation.quota_choice('freebuff', [quota]), quota)
        self.assertIn('Freebuff Unlimited · Session', presentation.usage_summary([quota]))
        presentation.page = 'usage'
        presentation.usage_provider = 'freebuff'
        with patch.dict(os.environ, {'DYNAMICLAKE_PLUGIN_FEATURES': 'lake,lakeLayout'}):
            view = presentation.lake([], [], [quota], {}, {'enableUsageTracking': True})
        wire = json.dumps(view, ensure_ascii=False)
        self.assertIn('Unlimited', wire)
        self.assertNotIn('0% used', wire)
        self.assertIn('unlimited messages per session', wire)
        self.assertIn('quota:freebuff', wire)
        self.assertIn('Settings → Billing', wire)

    def test_usage_monitor_adds_and_clears_freebuff_unlimited(self):
        monitor = UsageMonitor()
        monitor.refresh(True, provider='none')
        self.assertEqual([(s.provider, s.unlimited) for s in monitor.snapshots], [('freebuff', True)])
        monitor.refresh(False)
        self.assertEqual(monitor.snapshots, [])

    def test_setup_content_offers_freebuff_without_writes(self):
        presentation = Presentation(legacy)
        presentation.page = 'setup'
        with patch.dict(os.environ, {'DYNAMICLAKE_PLUGIN_FEATURES': 'lake,lakeLayout'}):
            view = presentation.lake([], [], [], {}, {})
        cards = next(item for item in view['lake']['content'] if item['type'] == 'scroll')
        titles = [child['title'] for card in cards['children'] if card['type'] == 'vstack'
                  for child in card['children'][0]['children'] if child['type'] == 'button']
        self.assertEqual(titles, ['Setup Claude', 'Setup Codex', 'Setup OpenCode', 'Setup Freebuff'])
        presentation.setup_provider = 'freebuff'
        with patch.dict(os.environ, {'DYNAMICLAKE_PLUGIN_FEATURES': 'lake,lakeLayout'}):
            detail = json.dumps(presentation.lake([], [], [], {}, {}))
        self.assertIn('open-provider:freebuff', detail)
        self.assertIn('guide:freebuff', detail)
        self.assertIn('unlimited messages per session', detail)

    def test_callbacks_and_capabilities_include_freebuff(self):
        controller = Controller(legacy)
        controller.client.send = lambda message: None
        controller.bridge.start = lambda: None
        controller.usage.refresh = lambda enabled, **kwargs: None
        controller.registry.collect = lambda values: {}
        self.assertTrue(controller.capabilities()['freebuff'].quota)
        controller.client.read_available = lambda timeout: [{
            'type': 'action', 'surface': 'lake', 'activityID': 'lake', 'actionID': 'setup-provider:freebuff'}]
        controller.handle_callbacks()
        self.assertEqual(controller.presentation.setup_provider, 'freebuff')
        controller.client.read_available = lambda timeout: [{
            'type': 'action', 'surface': 'lake', 'activityID': 'lake', 'actionID': 'quota:freebuff'}]
        controller.handle_callbacks()
        self.assertEqual(controller.presentation.usage_provider, 'freebuff')
        with patch('agent_runtime.subprocess.run') as run:
            run.return_value = type('Result', (), {'returncode': 0})()
            controller.client.read_available = lambda timeout: [{
                'type': 'action', 'surface': 'lake', 'activityID': 'lake', 'actionID': 'open-provider:freebuff'}]
            controller.handle_callbacks()
        self.assertEqual(run.call_args.args[0][:3], ['/usr/bin/open', '-b', 'com.freebuff.desktop'])

    def test_activity_switches_and_manifest_defaults(self):
        env_all = {'AI_AGENTS_ENABLE_CODEX': '1', 'AI_AGENTS_ENABLE_CLAUDE': '1',
                   'AI_AGENTS_ENABLE_OPENCODE': '1', 'AI_AGENTS_ENABLE_FREEBUFF': '1'}
        with patch.dict(os.environ, env_all):
            self.assertEqual(legacy.enabled_sources({}), legacy.SOURCES)
            values = {'showCodexActivity': False, 'showClaudeActivity': False, 'showOpenCodeActivity': False, 'showFreebuffActivity': False}
            self.assertEqual(legacy.enabled_sources(values), ())
            values['showCodexActivity'] = True
            self.assertEqual(legacy.enabled_sources(values), (legacy.CODEX,))
            values['showCodexActivity'] = False
            values['showFreebuffActivity'] = True
            self.assertEqual(legacy.enabled_sources(values), (legacy.FREEBUFF,))
        with patch.dict(os.environ, {**env_all, 'AI_AGENTS_ENABLE_FREEBUFF': '0'}):
            self.assertNotIn(legacy.FREEBUFF, legacy.enabled_sources({'showFreebuffActivity': True}))
        manifest = json.loads((Path(__file__).resolve().parents[1] / 'AIAgents.dynamiclakeplugin' / 'plugin.json').read_text())
        settings = {item['id']: item for item in manifest['settings']}
        for key, title in (('showClaudeActivity', 'Show Claude activity'), ('showCodexActivity', 'Show Codex activity'),
                           ('showOpenCodeActivity', 'Show OpenCode activity'), ('showFreebuffActivity', 'Show Freebuff activity')):
            self.assertEqual(settings[key]['title'], title)
            self.assertTrue(settings[key]['default'])

    def test_disabled_agents_are_not_collected(self):
        from agent_runtime import ProviderRegistry
        registry = ProviderRegistry(legacy)
        called = []
        for provider in registry.providers:
            provider.sessions = lambda key=provider.key: called.append(key) or []
        registry.collect({'showClaudeActivity': False, 'showCodexActivity': True,
                          'showOpenCodeActivity': False, 'showFreebuffActivity': False})
        self.assertEqual(called, ['codex'])
        self.assertEqual(registry.health['freebuff'], 'Disabled')

    def test_disabled_provider_callbacks_and_capabilities_are_ignored(self):
        with patch.object(legacy, 'plugin_settings', return_value={'showFreebuffActivity': False}):
            controller = Controller(legacy)
            controller.client.send = lambda message: None
            controller.registry.collect = lambda values: {}
            controller.usage.refresh = lambda enabled, **kwargs: None
            self.assertNotIn('freebuff', controller.capabilities())
            for action in ('setup-provider:freebuff', 'quota:freebuff', 'open-provider:freebuff'):
                controller.client.read_available = lambda timeout, action=action: [{
                    'type': 'action', 'surface': 'lake', 'activityID': 'lake', 'actionID': action}]
                with patch('agent_runtime.subprocess.run') as run:
                    controller.handle_callbacks()
                run.assert_not_called()
            self.assertIsNone(controller.presentation.setup_provider)
            self.assertIsNone(controller.presentation.usage_provider)

    def test_usage_monitor_excludes_disabled_providers(self):
        monitor = UsageMonitor()
        started = []
        def fake(name):
            def read(cancel=None):
                started.append(name)
                return []
            return read
        with patch('agent_usage.read_codex_quota', side_effect=fake('codex')), \
             patch('agent_usage.read_opencode_quota', side_effect=fake('opencode')):
            monitor.refresh(True, providers={'codex'})
            monitor.workers['codex'].join(2)
            self.assertEqual(started, ['codex'])
            self.assertEqual(monitor.snapshots, [])
            self.assertEqual(monitor.status['opencode'], 'Disabled')
            monitor.refresh(True, providers={'freebuff'})
            self.assertEqual([(s.provider, s.unlimited) for s in monitor.snapshots], [('freebuff', True)])
            self.assertEqual(monitor.status['codex'], 'Disabled')
            self.assertEqual(monitor.status['opencode'], 'Disabled')
            monitor.refresh(True, providers={'claude', 'freebuff'})
            self.assertEqual([(s.provider, s.unlimited) for s in monitor.snapshots], [('freebuff', True)])
            monitor.refresh(True, providers=set())
            self.assertEqual(monitor.snapshots, [])
            self.assertEqual(monitor.health, 'Disabled')
        monitor.close()


if __name__ == '__main__':
    unittest.main()
