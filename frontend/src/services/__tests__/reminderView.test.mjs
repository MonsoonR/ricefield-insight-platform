import assert from 'node:assert/strict';

const view = await import('../reminderView.ts');

const reminders = [
  { reminder_id: 'a', category: 'water', level: 'attention', triggered_at: '2025-07-20T01:00:00+08:00', resolved_at: '2025-07-20T13:00:00+08:00', threshold: '≥ 2 cm（拔节孕穗期下限）' },
  { reminder_id: 'b', category: 'water', level: 'warning', triggered_at: '2025-07-21T23:00:00+08:00', resolved_at: null, threshold: '≥ 2 cm' },
  { reminder_id: 'c', category: 'environment', level: 'warning', triggered_at: '2025-07-22T01:00:00+08:00', resolved_at: '2025-07-25T01:00:00+08:00', threshold: '≥ 17 °C' },
  { reminder_id: 'd', category: 'growth_stage', level: 'info', triggered_at: '2025-07-05T08:00:00+08:00', resolved_at: null, threshold: '有效积温 ≥ 471 °C·d' },
];

// 五类固定顺序，空类别为 0
const stats = view.categoryStats(reminders);
assert.deepEqual(stats.map((s) => [s.category, s.total, s.worstLevel]), [
  ['water', 2, 'warning'], ['environment', 1, 'warning'], ['growth_stage', 1, 'info'], ['device', 0, null], ['data_quality', 0, null],
]);

// 级别高的在前，同级按时间倒序
assert.deepEqual(view.sortReminders(reminders).map((r) => r.reminder_id), ['c', 'b', 'a', 'd']);

// 阈值解析（含全角负号）
assert.equal(view.parseThresholdValue('≥ 2 cm（拔节孕穗期下限）'), 2);
assert.equal(view.parseThresholdValue('> −15 cm（干湿交替复水参考）'), -15);
assert.equal(view.parseThresholdValue('按小时上报，不应缺失'), null);

// 持续时长
assert.equal(view.formatDuration(reminders[0]), '12 小时');
assert.equal(view.formatDuration(reminders[2]), '3 天');
assert.equal(view.formatDuration(reminders[1]), '未解除');

// 证据图带阈值线
const option = view.buildEvidenceOption({
  reminder: reminders[0],
  rule: {},
  evidence_readings: [
    { observation_id: 'x', metric_code: 'water_level', observed_time: '2025-07-20T01:00:00+08:00', value: 1.2, unit: 'cm', quality_flag: 'normal' },
  ],
});
assert.deepEqual(option.series[0].data, [1.2]);
assert.deepEqual(option.series[0].markLine.data, [{ yAxis: 2 }]);
assert.deepEqual(option.xAxis.data, ['07-20 01:00']);

console.log('reminderView service tests passed');
