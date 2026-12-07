import assert from 'node:assert/strict';

const modes = await import('../mapColorModes.ts');

const feature = (code, value, extra = {}) => ({
  type: 'Feature',
  geometry: { type: 'Polygon', coordinates: [] },
  properties: { plot_id: `p-${code}`, plot_code: code, value, fill_color: '#000000', ...extra },
});
const collection = (features) => ({ type: 'FeatureCollection', features });

// 偏离目标：低于下限为负、高于上限为正、区间内为 0；缺值返回 null。
assert.equal(modes.targetDeviation({ value: 0.9, target_min: 2, target_max: 6 }), -1.1);
assert.equal(modes.targetDeviation({ value: 14.7, target_min: 2, target_max: 6 }), 8.7);
assert.equal(modes.targetDeviation({ value: 4, target_min: 2, target_max: 6 }), 0);
assert.equal(modes.targetDeviation({ value: null, target_min: 2, target_max: 6 }), null);
assert.equal(modes.targetDeviation({ value: 4 }), null);

// 色阶插值：端点外取端点色，0 取中间色。
assert.equal(modes.colorAt(null, [[0, '#000000'], [1, '#FFFFFF']]), '#CFD6D1');
assert.equal(modes.colorAt(-5, [[0, '#000000'], [1, '#FFFFFF']]), '#000000');
assert.equal(modes.colorAt(0.5, [[0, '#000000'], [1, '#FFFFFF']]), '#808080');

// 变化色阶对称，至少 ±1。
assert.deepEqual(modes.changeStops([null, 0.2], true).map(([v]) => v), [-1, -0.5, 0, 0.5, 1]);
assert.deepEqual(modes.changeStops([-3.2, 1], false).map(([v]) => v), [-4, -2, 0, 2, 4]);

const today = collection([
  feature('A01', 9, { target_min: 2, target_max: 13 }),
  feature('A02', 4, { target_min: 2, target_max: 6 }),
  feature('B02', 14.7, { target_min: 2, target_max: 13 }),
  feature('B03', null, { target_min: 2, target_max: 6 }),
]);

// 数值模式原样返回。
const plain = modes.recolorFeatures(today, 'value', { legend: null, metricName: '田面水位', unit: 'cm' });
assert.equal(plain.collection, today);
assert.equal(plain.valueUnit, 'cm');

// 相对目标：标签自带单位，图例标题带"相对目标"，原始读数保留在 raw_value。
const target = modes.recolorFeatures(today, 'target', { legend: null, metricName: '田面水位', unit: 'cm' });
const byCode = Object.fromEntries(target.collection.features.map((item) => [item.properties.plot_code, item.properties]));
assert.equal(byCode.A02.value, '在目标内');
assert.equal(byCode.B02.value, '偏高 1.7 cm');
assert.equal(byCode.B02.raw_value, 14.7);
assert.equal(byCode.B03.value, null);
assert.equal(byCode.B03.fill_color, '#CFD6D1');
assert.equal(target.valueUnit, '');
assert.equal(target.legendTitle, '田面水位 · 相对目标');
assert.equal(today.features[0].properties.value, 9, '不改动传入的图层');

// 较前一天：按 plot_id 对齐，缺对比值为无数据。
const yesterday = collection([feature('A01', 15), feature('A02', 3.2), feature('B02', 15.1)]);
const change = modes.recolorFeatures(today, 'change1', { legend: null, metricName: '田面水位', unit: 'cm', metricCode: 'water_level', previous: yesterday });
const changed = Object.fromEntries(change.collection.features.map((item) => [item.properties.plot_code, item.properties.value]));
assert.deepEqual(changed, { A01: '−6 cm', A02: '+0.8 cm', B02: '−0.4 cm', B03: null });
assert.equal(change.legend.color_stops[0][0], -6);
assert.equal(change.legendTitle, '田面水位 · 较前一天');

// 最高 / 最低：相对目标找偏离最大；变化模式找最大增减。
assert.deepEqual(modes.extremes(target.collection, 'target'), { high: { code: 'B02', value: 1.7 } });
assert.deepEqual(modes.extremes(change.collection, 'change1', yesterday), { high: { code: 'A02', value: 0.8 }, low: { code: 'A01', value: -6 } });
assert.deepEqual(modes.extremes(plain.collection, 'value'), { high: { code: 'B02', value: 14.7 }, low: { code: 'A02', value: 4 } });

// 日期回推：超出季节范围返回 undefined。
assert.equal(modes.shiftDate('2025-07-22', 7, ['2025-07-15', '2025-07-22']), '2025-07-15');
assert.equal(modes.shiftDate('2025-05-20', 1, ['2025-05-20']), undefined);

console.log('mapColorModes tests passed');
