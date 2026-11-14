import assert from 'node:assert/strict';

const view = await import('../compareView.ts');

const items = [
  { rank: 1, plot_id: 'p-B02', plot_code: 'B02', region: '试验二区', value: 14.7, unit: 'cm', quality_flag: 'normal', observed_at: '2025-07-22' },
  { rank: 2, plot_id: 'p-A01', plot_code: 'A01', region: '试验一区', value: 9, unit: 'cm', quality_flag: 'normal', observed_at: '2025-07-22' },
  { rank: 3, plot_id: 'p-A02', plot_code: 'A02', region: '试验一区', value: 4, unit: 'cm', quality_flag: 'normal', observed_at: '2025-07-22' },
  { rank: 4, plot_id: 'p-A03', plot_code: 'A03', region: '试验一区', value: null, unit: 'cm', quality_flag: 'missing', observed_at: '2025-07-22' },
];

// 与均值差：均值只用有值的地块（9.23），缺失保持 null
const rows = view.withDeviation(items);
assert.deepEqual(rows.map((row) => row.diff), [5.47, -0.23, -5.23, null]);

// 区域统计：缺失不参与均值与极值
const stats = view.regionStats(items);
assert.deepEqual(stats.map((s) => [s.region, s.count, s.mean]), [['试验一区', 3, 6.5], ['试验二区', 1, 14.7]]);
assert.deepEqual(stats[0].min, { value: 4, plot: 'A02' });
assert.deepEqual(stats[0].max, { value: 9, plot: 'A01' });

// 排行图：数值模式使用坐标轴建议；差值模式画 0 线；非正常质量用橙色
const ranking = view.buildRankingOption(rows, 'value', { min: 2, max: 16 }, 'cm');
assert.deepEqual(ranking.xAxis.data, ['B02', 'A01', 'A02', 'A03']);
assert.equal(ranking.yAxis.min, 2);
assert.equal(ranking.series[0].data[3].itemStyle.color, '#EA580C');
const deviation = view.buildRankingOption(rows, 'deviation', { min: 2, max: 16 }, 'cm');
assert.equal(deviation.yAxis.min, undefined);
assert.deepEqual(deviation.series[0].markLine.data, [{ yAxis: 0 }]);

// 趋势叠加：选中地块加粗，其余淡化；游标只画一次
const trend = view.buildTrendCompareOption({
  metric_code: 'water_level', metric_name: '田面水位', unit: 'cm', granularity: 'day',
  items: [
    { plot_id: 'p-A01', plot_code: 'A01', series: { points: [{ observed_at: '2025-07-21', value: 3 }, { observed_at: '2025-07-22', value: 9 }] } },
    { plot_id: 'p-A02', plot_code: 'A02', series: { points: [{ observed_at: '2025-07-21', value: 1 }, { observed_at: '2025-07-22', value: null }] } },
  ],
}, 'p-A02', '2025-07-22');
assert.equal(trend.series[0].lineStyle.opacity, 0.35);
assert.equal(trend.series[1].lineStyle.opacity, 1);
assert.deepEqual(trend.series[1].data, [1, null]);
assert.deepEqual(trend.series[0].markLine.data, [{ xAxis: '2025-07-22' }]);
assert.equal(trend.series[1].markLine, undefined);

// 小时粒度：时间轴取并集，缺测时刻为 null；当日用底色带标出
const hourly = view.buildTrendCompareOption({
  metric_code: 'water_level', metric_name: '田面水位', unit: 'cm', granularity: 'hour',
  items: [
    { plot_id: 'p-A01', plot_code: 'A01', series: { points: [
      { observed_at: '2025-07-21', observed_time: '2025-07-21T23:00:00+08:00', value: 3 },
      { observed_at: '2025-07-22', observed_time: '2025-07-22T00:00:00+08:00', value: 4 },
      { observed_at: '2025-07-22', observed_time: '2025-07-22T01:00:00+08:00', value: 5 },
    ] } },
    { plot_id: 'p-A03', plot_code: 'A03', series: { points: [
      { observed_at: '2025-07-22', observed_time: '2025-07-22T01:00:00+08:00', value: 7 },
    ] } },
  ],
}, undefined, '2025-07-22');
assert.deepEqual(hourly.xAxis.data, ['2025-07-21 23:00', '2025-07-22 00:00', '2025-07-22 01:00']);
assert.deepEqual(hourly.series[1].data, [null, null, 7]);
assert.deepEqual(hourly.series[0].markArea.data, [[{ xAxis: '2025-07-22 00:00' }, { xAxis: '2025-07-22 01:00' }]]);
assert.equal(hourly.series[0].markLine, undefined);

// 偏离目标区间：低于下限为负、高于上限为正、区间内为 0；缺目标带的不计
const targetTrend = {
  metric_code: 'water_level', metric_name: '田面水位', unit: 'cm', granularity: 'day',
  items: [
    { plot_id: 'p-B02', plot_code: 'B02', series: { points: [], target_band: [{ date: '2025-07-22', min: 2, max: 6, target_name: '拔节孕穗期' }] } },
    { plot_id: 'p-A01', plot_code: 'A01', series: { points: [], target_band: [{ date: '2025-07-22', min: 2, max: 20, target_name: '拔节孕穗期' }] } },
    { plot_id: 'p-A02', plot_code: 'A02', series: { points: [], target_band: [{ date: '2025-07-22', min: 5, max: 8, target_name: '拔节孕穗期' }] } },
  ],
};
const targets = view.targetDeviations(rows, targetTrend, '2025-07-22');
assert.equal(targets.get('p-B02').deviation, 8.7);
assert.equal(targets.get('p-A01').deviation, 0);
assert.equal(targets.get('p-A02').deviation, -1);
assert.equal(targets.has('p-A03'), false);
assert.equal(view.mostOffTarget(targets), 'p-B02');
assert.equal(view.mostOffTarget(new Map()), undefined);

const targetRanking = view.buildRankingOption(rows, 'target', null, 'cm', targets);
assert.deepEqual(targetRanking.xAxis.data, ['B02', 'A02', 'A01', 'A03']);
assert.equal(targetRanking.series[0].data[0].itemStyle.color, '#2B7FB8');
assert.equal(targetRanking.series[0].data[1].itemStyle.color, '#C99A2E');
assert.equal(targetRanking.series[0].data[2].itemStyle.color, '#2E8B57');

console.log('compareView service tests passed');
