import assert from 'node:assert/strict';

const charts = await import('../plotProfileCharts.ts');
const overviewCharts = await import('../overviewCharts.ts');
const playback = await import('../playback.ts');

// 生育期配色与时间轴一致
assert.deepEqual(charts.GROWTH_STAGE_COLORS, playback.STAGE_COLORS);

const growth = {
  plot_id: 'p', plot_code: 'B03', transplant_date: '2025-05-25',
  records: [
    { stage_code: 'recovering', stage_name: '返青期', start_date: '2025-05-25', end_date: '2025-05-26' },
    { stage_code: 'tillering', stage_name: '分蘖期', start_date: '2025-05-27', end_date: null },
  ],
  thresholds: {},
  accumulated_temperature: [
    { date: '2025-05-25', value: 7 }, { date: '2025-05-26', value: 15 }, { date: '2025-05-27', value: 24 },
  ],
  expected_heading_date: '2025-05-27',
  expected_maturity_date: null,
};

const progress = charts.buildGrowthProgressOption(growth, '2025-05-26');
const line = progress.series[0];
assert.deepEqual(line.data, [7, 15, 24]);
// 阶段色块：未结束的阶段延伸到曲线末端
assert.equal(line.markArea.data.length, 2);
assert.equal(line.markArea.data[1][1].xAxis, '2025-05-27');
// 预计抽穗 + 当前日期；预计成熟为空时不画
assert.deepEqual(line.markLine.data.map((item) => item.name), ['预计抽穗', '当前']);

const water = {
  metric_code: 'water_level', metric_name: '田面水位', unit: 'cm',
  points: [{ observed_at: '2025-07-21', value: 1.2 }, { observed_at: '2025-07-22', value: 5.5 }],
  target_band: [],
};
const option = overviewCharts.buildWaterManagementOption(water, [
  { event_type: 'irrigation', event_name: '复水', started_at: '2025-07-22T03:00:00+08:00' },
  { event_type: 'fertilization', event_name: '追肥', started_at: '2025-07-22T07:00:00+08:00' },
  { event_type: 'drainage', event_name: '排水', started_at: '2025-08-30T07:00:00+08:00' },
], '2025-07-22');
const marks = option.series[2].markPoint.data;
// 只标水分管理相关事件，且只在曲线日期范围内
assert.deepEqual(marks.map((item) => [item.name, item.coord]), [['复水', ['2025-07-22', 5.5]]]);

console.log('plotProfileCharts service tests passed');
