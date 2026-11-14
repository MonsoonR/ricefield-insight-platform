import assert from 'node:assert/strict';

const view = await import('../plotProfileView.ts');

// 设备名
assert.equal(view.deviceLabel('demo-ricefield-2025-FN-A02'), 'FN-A02');
assert.equal(view.deviceLabel('demo-ricefield-2025-WS-01'), 'WS-01');
assert.equal(view.deviceLabel('sensor-x'), 'sensor-x');
assert.equal(view.deviceLabel(undefined), '--');

// 分组
assert.equal(view.snapshotGroup('1h'), 'monitor');
assert.equal(view.snapshotGroup('1d'), 'survey');
assert.equal(view.snapshotGroup('5d'), 'survey');
assert.equal(view.snapshotGroup('season'), 'lab');

// 变化用差值，不用百分比
assert.deepEqual(view.snapshotChange(-19, -18.2, 'cm'), { text: '-0.8 cm', direction: 'down' });
assert.deepEqual(view.snapshotChange(0.3, 0, 'cm'), { text: '+0.3 cm', direction: 'up' });
assert.deepEqual(view.snapshotChange(77, 77, '%'), { text: '持平', direction: 'flat' });
assert.deepEqual(view.snapshotChange(1, null), { text: '--', direction: 'none' });
assert.deepEqual(view.snapshotChange(6.24, 6.19, 'pH', 2), { text: '+0.05 pH', direction: 'up' });

// 当日提醒与最高级别
const reminders = [
  { id: 'a', level: 'warning', triggered_at: '2025-07-21T23:00:00+08:00', resolved_at: '2025-07-22T08:00:00+08:00' },
  { id: 'b', level: 'attention', triggered_at: '2025-06-05T08:00:00+08:00', resolved_at: null },
  { id: 'c', level: 'critical', triggered_at: '2025-07-01T08:00:00+08:00', resolved_at: '2025-07-03T08:00:00+08:00' },
  { id: 'd', level: 'info', triggered_at: '2025-07-25T08:00:00+08:00', resolved_at: null },
];
const active = view.remindersActiveOn(reminders, '2025-07-22');
assert.deepEqual(active.map((r) => r.id), ['a', 'b']);
assert.equal(view.worstReminderLevel(active), 'warning');
assert.equal(view.worstReminderLevel([]), null);
assert.deepEqual(view.remindersActiveOn(reminders, null).map((r) => r.id), ['b', 'd']);

console.log('plotProfileView service tests passed');
