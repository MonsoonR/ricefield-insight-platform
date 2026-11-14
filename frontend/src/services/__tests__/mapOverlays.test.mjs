import assert from 'node:assert/strict';

const overlays = await import('../mapOverlays.ts');

// 每像素 1.3 m、最长 110 px → 最长 143 m，取 100 m，宽 77 px
assert.deepEqual(overlays.niceScaleBar(1.3, 110), { width: 77, meters: 100, label: '100 m' });
// 每像素 4 m → 最长 440 m，取 200 m
assert.equal(overlays.niceScaleBar(4, 110).label, '200 m');
// 千米级
assert.equal(overlays.niceScaleBar(30, 110).label, '2 km');
// 无法计算时不显示
assert.equal(overlays.niceScaleBar(0), null);
assert.equal(overlays.niceScaleBar(Number.NaN), null);

// 取景坐标：Polygon 与 MultiPolygon 都能取出，非法值跳过
assert.deepEqual(overlays.collectLonLatPoints([
  { geometry: { type: 'Polygon', coordinates: [[[124.1, 45.1], [124.2, 45.1], [124.2, 45.2]]] } },
  { geometry: { type: 'MultiPolygon', coordinates: [[[[124.3, 45.3, 10], [Number.NaN, 45]]]] } },
  { geometry: null },
]), [[124.1, 45.1], [124.2, 45.1], [124.2, 45.2], [124.3, 45.3]]);

console.log('mapOverlays service tests passed');
