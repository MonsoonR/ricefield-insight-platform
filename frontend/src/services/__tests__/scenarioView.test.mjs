import assert from 'node:assert/strict';

const view = await import('../scenarioView.ts');

const totals = (code, irrigation, extra = {}) => ({
  strategy_code: code,
  irrigation_mm: irrigation,
  irrigation_m3: irrigation * 10,
  irrigation_count: 10,
  rainfall_mm: 232,
  drainage_mm: 140,
  percolation_mm: code === 'awd' ? 210 : 300,
  evapotranspiration_mm: 480,
  storage_change_mm: -120,
  no_standing_water_hours: 400,
  root_stress_hours: 0,
  ...extra,
});

const data = {
  scenario_id: 'demo',
  awd_threshold_cm: 20,
  threshold_options: [10, 15, 20],
  root_stress_level_cm: -15,
  season_start: '2025-05-20',
  season_end: '2025-05-22',
  strategies: [
    { code: 'continuous_flooding', name: '常规淹灌', rules: ['a'] },
    { code: 'awd', name: '干湿交替', rules: ['b'] },
  ],
  field: [totals('continuous_flooding', 600), totals('awd', 450, { irrigation_count: 12, root_stress_hours: 30 })],
  saving: { irrigation_m3: 1500, irrigation_mm: 150, irrigation_percent: 25, irrigation_count: -2 },
  plots: [
    {
      plot_id: 'p-A01', plot_code: 'A01', region: '试验一区', area_mu: 9.24,
      results: [totals('continuous_flooding', 591), totals('awd', 440, { root_stress_hours: 5 })],
      saving: { irrigation_m3: 1, irrigation_mm: 151, irrigation_percent: 25.5, irrigation_count: 1 },
    },
  ],
  series: {
    plot_id: 'p-A01', plot_code: 'A01', start: '2025-05-20T00:00:00+08:00', step_hours: 1,
    levels: [
      { strategy_code: 'continuous_flooding', values: [4, 3.9, 3.8] },
      { strategy_code: 'awd', values: [4, 3.5, -1] },
    ],
  },
  phases: [
    { strategy_code: 'awd', code: 'shallow', name: '返青浅水', start_date: '2025-05-20', end_date: '2025-05-31' },
    { strategy_code: 'awd', code: 'awd', name: '干湿交替（落干至 −20 cm）', start_date: '2025-06-01', end_date: '2025-06-27' },
    { strategy_code: 'awd', code: 'deep_water', name: '深水护胎', start_date: '2025-07-18', end_date: '2025-07-21' },
    { strategy_code: 'continuous_flooding', code: 'flooding', name: '淹灌', start_date: '2025-05-20', end_date: '2025-09-07' },
  ],
  daily: [
    { date: '2025-05-20', rainfall_mm: 0, cumulative_irrigation_m3: { continuous_flooding: 0, awd: 0 } },
    { date: '2025-05-21', rainfall_mm: 8, cumulative_irrigation_m3: { continuous_flooding: 120, awd: 80 } },
  ],
  assumptions: [],
};

// 逐时展开：按 start + i × step，时间戳用场景时区（+08:00）。
const points = view.levelPoints(data.series.start, 1, [1, 2]);
assert.equal(points[0][0], Date.parse('2025-05-20T00:00:00+08:00'));
assert.equal(points[1][0] - points[0][0], 3600 * 1000);
assert.equal(view.dayStart('2025-05-21'), Date.parse('2025-05-20T16:00:00Z'));

// 格式化
assert.equal(view.formatVolume(24305.7), '2.43 万 m³');
assert.equal(view.formatVolume(5918), '5,918 m³');
assert.equal(view.formatHours(0), '0');
assert.equal(view.signedCm(-15), '−15 cm');
assert.equal(view.formatHours(10), '10 小时');
assert.equal(view.formatHours(516), '约 21.5 天');

// 指标卡：节水百分比、次数增加的写法、缺水风险转红
const kpis = view.scenarioKpis(data);
assert.equal(kpis.length, 4);
assert.equal(kpis[1].label, '干湿交替 · 全季灌水（落干 −20 cm）');
assert.equal(kpis[2].value, '25%');
assert.match(kpis[2].note, /多 2 次/);
assert.equal(kpis[3].value, '30 小时');
assert.equal(kpis[3].tone, 'red');
assert.deepEqual(view.scenarioKpis(undefined), []);

// 阶段底色只取干湿交替里需要着色的阶段（自然落干、常规淹灌不着色）
const areas = view.awdPhaseAreas(data);
assert.deepEqual(areas.map((item) => item.code), ['shallow', 'deep_water']);
assert.equal(areas[0].days, 12);
assert.equal(areas[1].end - areas[1].start, 4 * 24 * 3600 * 1000);

// 水位图：两条线 + 降水；复水线 −20 与根层缺水线 −15 分开画；短于 7 天的阶段不写标签
const level = view.buildScenarioLevelOption(data);
assert.deepEqual(level.series.map((item) => item.name), ['常规淹灌', '干湿交替', '日降水 mm']);
assert.equal(level.series[0].lineStyle.color, view.STRATEGY_COLORS.continuous_flooding);
assert.deepEqual(level.series[0].markLine.data.map((item) => item.yAxis), [0, -20, -15]);
assert.deepEqual(level.series[0].markArea.data.map(([start]) => start.itemStyle.color), [view.PHASE_COLORS.shallow, view.PHASE_COLORS.deep_water]);
assert.equal(level.series[0].markArea.data[0][0].label.show, false, '阶段名写在图例里，图内不放文字');
assert.equal(level.xAxis.axisLabel.hideOverlap, true);
assert.equal(level.series[1].markArea, undefined);
assert.equal(level.series[2].data.length, 1, '降水只画有雨的日子');
assert.equal(level.dataZoom[0].zoomOnMouseWheel, 'ctrl', '滚轮留给页面滚动');
assert.equal(kpis[3].note, '8 块田累计；敏感期水位低于 −15 cm');
const sameLine = view.buildScenarioLevelOption({ ...data, awd_threshold_cm: 15 });
assert.deepEqual(sameLine.series[0].markLine.data.map((item) => item.yAxis), [0, -15], '复水线与风险线重合时只画一条');

// 累计灌水与水量平衡
const cumulative = view.buildCumulativeOption(data);
assert.equal(cumulative.series[1].data[1][1], 80);
const balance = view.buildBalanceOption(data);
assert.deepEqual(balance.xAxis.data, ['灌水', '降水', '蒸散', '渗漏', '排水']);
assert.deepEqual(balance.series[1].data, [450, 232, 480, 210, 140]);

// 分地块行
const rows = view.plotRows(data.plots);
assert.deepEqual(rows[0], {
  plotId: 'p-A01', plotCode: 'A01', region: '试验一区', areaMu: 9.24,
  floodingMm: 591, floodingCount: 10, awdMm: 440, awdCount: 10, savingPercent: 25.5, stressHours: 5,
});

console.log('scenarioView tests passed');
