import assert from 'node:assert/strict';

const ramp = await import('../colorRamp.ts');

const waterStops = [[-20, '#8A6A3F'], [-8, '#D9C9A3'], [0, '#EEF0E6'], [6, '#8CC3DF'], [15, '#2B7FB8']];

// 渐变按数值位置分布，0 cm 在 -20..15 的 57.1% 处
const gradient = ramp.buildLegendGradient(waterStops);
assert.ok(gradient.startsWith('linear-gradient(90deg, #8A6A3F 0.0%'));
assert.ok(gradient.includes('#EEF0E6 57.1%'));
assert.ok(gradient.endsWith('#2B7FB8 100.0%)'));
assert.equal(ramp.buildLegendGradient([]), ramp.NO_DATA_COLOR);

// 刻度
const ticks = ramp.buildLegendTicks(waterStops, 0);
assert.deepEqual(ticks.map((tick) => tick.label), ['-20', '-8', '0', '6', '15']);
assert.equal(ticks[0].percent, 0);
assert.equal(ticks[4].percent, 100);

// 取色与后端一致：端点、中点、越界、无数据
assert.equal(ramp.colorForValue(0, waterStops), '#EEF0E6');
assert.equal(ramp.colorForValue(-30, waterStops), '#8A6A3F');
assert.equal(ramp.colorForValue(99, waterStops), '#2B7FB8');
assert.equal(ramp.colorForValue(null, waterStops), ramp.NO_DATA_COLOR);
assert.equal(ramp.colorForValue(3, [[0, '#000000'], [6, '#FFFFFF']]), '#808080');

console.log('colorRamp service tests passed');
