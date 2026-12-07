import assert from 'node:assert/strict';

const charts = await import('../overviewCharts.ts');

const water = {
  metric_code: 'water_level',
  metric_name: '田面水位',
  unit: 'cm',
  points: [
    { observed_at: '2025-07-21', value: 3.1, quality_flag: 'normal', batch_id: 'b', data_source_id: 's' },
    { observed_at: '2025-07-22', value: null, quality_flag: 'missing', batch_id: 'b', data_source_id: 's' },
  ],
  target_band: [
    { date: '2025-07-21', target_code: 'jointing_booting', target_name: '拔节孕穗期', min: 2, max: 6 },
    { date: '2025-07-22', target_code: 'jointing_booting', target_name: '拔节孕穗期', min: 2, max: 20 },
  ],
};

const option = charts.buildWaterLevelOption(water, '2025-07-22');
const [lower, band, line] = option.series;
assert.deepEqual(option.xAxis.data, ['2025-07-21', '2025-07-22']);
// 目标带：下限 + 宽度堆叠
assert.deepEqual(lower.data, [2, 2]);
assert.deepEqual(band.data, [4, 18]);
// 下限为负（晒田 −15 ~ 0）时也必须叠在下限上：stackStrategy 'all'，否则 ECharts 把正负值分开叠，带子被画到 0 以上
assert.equal(lower.stackStrategy, 'all');
assert.equal(band.stackStrategy, 'all');
// 小图只留两档纵轴刻度
assert.equal(charts.buildWaterLevelOption(water, undefined, true).yAxis.splitNumber, 2);
// 缺失值保持断点，不补 0
assert.deepEqual(line.data, [3.1, null]);
// 田面参考线 + 当前日期游标
const pick = (items) => items.map(({ xAxis, yAxis }) => (xAxis !== undefined ? { xAxis } : { yAxis }));
assert.deepEqual(pick(line.markLine.data), [{ yAxis: 0 }, { xAxis: '2025-07-22' }]);
// 只有田面线带文字，当前日期竖线不显示文字（之前会被误标成"田面"）
assert.equal(line.markLine.data[0].label.formatter, '田面 0 cm');
assert.equal(line.markLine.data[1].label.show, false);

// 紧凑模式不显示坐标轴标签与图例
const compact = charts.buildWaterLevelOption(water, undefined, true);
assert.equal(compact.legend, undefined);
assert.deepEqual(pick(compact.series[2].markLine.data), [{ yAxis: 0 }]);
assert.equal(compact.series[2].markLine.data[0].label.show, false);

const weather = charts.buildWeatherOption([
  { metric_code: 'air_temperature', metric_name: '气温', unit: '°C', points: [{ observed_at: '2025-07-19', value: 15.4 }] },
  { metric_code: 'rainfall', metric_name: '降水量', unit: 'mm', points: [{ observed_at: '2025-07-19', value: 18 }] },
], '2025-07-19');
assert.deepEqual(weather.series[0].data, [18]);
assert.deepEqual(weather.series[1].data, [15.4]);
assert.deepEqual(pick(weather.series[1].markLine.data), [{ yAxis: 17 }, { xAxis: '2025-07-19' }]);
assert.equal(weather.series[1].markLine.data[1].label.show, false);

// 通用单指标折线：缺失断开、合理范围底色、当前日期竖线无文字
const metricLine = charts.buildMetricLineOption(
  { metric_code: 'air_temperature', metric_name: '气温', unit: '°C', points: [{ observed_at: '2025-07-21', value: 21 }, { observed_at: '2025-07-22', value: null }] },
  { currentDate: '2025-07-22', normalRange: { min: -10, max: 40 } },
);
assert.deepEqual(metricLine.series[0].data, [21, null]);
assert.deepEqual(metricLine.series[0].markArea.data, [[{ yAxis: -10 }, { yAxis: 40 }]]);
assert.deepEqual(pick(metricLine.series[0].markLine.data), [{ xAxis: '2025-07-22' }]);
assert.equal(charts.buildMetricLineOption(undefined).series[0].markArea, undefined);

console.log('overviewCharts service tests passed');
