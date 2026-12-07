import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { runInNewContext } from 'node:vm';
import { parse, compileScript } from '@vue/compiler-sfc';
import ts from 'typescript';
import * as vue from 'vue';
import * as mapAnalysis from '../mapAnalysis.ts';
import * as overviewCharts from '../overviewCharts.ts';
import * as mapColorModes from '../mapColorModes.ts';

// Execute the actual page setup with real Vue watchers and controlled HTTP promises.
// This checks async page state; it does not render DOM, WebGL or browser screenshots.
const source = readFileSync(new URL('../../pages/MapAnalysisPage.vue', import.meta.url), 'utf8');
const { descriptor } = parse(source);
const compiled = compileScript(descriptor, { id: 'map-page-regression' });
const { outputText } = ts.transpileModule(compiled.content, {
  compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
});
const flush = async () => {
  await vue.nextTick();
  await new Promise((resolve) => setImmediate(resolve));
  await vue.nextTick();
};
const deferred = () => {
  let resolve;
  let reject;
  const promise = new Promise((yes, no) => { resolve = yes; reject = no; });
  return { promise, resolve, reject };
};
const properties = (plotId = 'A01', value = 42, observedAt = '2026-05-02') => ({
  plot_id: plotId, plot_code: plotId, plot_name: `地块${plotId}`,
  value, observed_at: observedAt, unit: 'SPAD', metric_code: 'chlorophyll',
  quality_flag: 'normal', batch_id: 'demo-batch', data_source_id: 'demo-source',
});
const layer = (...items) => ({ layers: [{ feature_collection: {
  type: 'FeatureCollection', features: items.map((item) => ({
    type: 'Feature', geometry: { type: 'Polygon', coordinates: [] }, properties: item,
  })),
} }] });
const seriesFor = (plotId, metricCode = 'chlorophyll', value = 42) => ({
  plot_id: plotId, series: [{ metric_code: metricCode, metric_name: metricCode,
    points: [{ observed_at: '2026-05-02', value }] }],
});

async function pageFixture(t, query = {}) {
  const route = vue.reactive({ query });
  const api = {
    fetchMetrics: async () => ({ items: [
      { metric_code: 'chlorophyll', metric_name: '叶绿素', unit: 'SPAD' },
      { metric_code: 'ph', metric_name: 'pH', unit: '' },
    ] }),
    fetchDates: async () => ({ items: ['2026-05-01', '2026-05-02'] }),
    fetchMapLayers: async () => layer(properties(), properties('B01')),
    fetchPlotSummary: async (plotId) => ({ plot: { plot_id: plotId }, latest_observations: [] }),
    fetchPlotSeries: async ({ plotId, metricCode }) => seriesFor(plotId, metricCode),
    fetchCurrentScenario: async () => ({ default_date: '2026-05-02' }),
    getApiErrorMessage: (_error, fallback) => fallback,
  };
  // 回放 store 替身：只记录日期与选中地块；不启动定时器。
  const playback = vue.reactive({
    seasonStart: '', seasonEnd: '', defaultDate: '', currentDate: '', selectedPlotId: undefined, playing: false,
    initSeason(season) { this.seasonStart = season.start; this.seasonEnd = season.end; this.defaultDate = season.defaultDate; },
    setDate(date) { this.currentDate = date; },
    selectPlot(plotId) { this.selectedPlotId = plotId; },
    step() {}, toggle() {}, pause() {},
  });
  const mounted = [];
  const unmounted = [];
  const scope = vue.effectScope();
  const module = { exports: {} };
  const require = (id) => {
    if (id === 'vue') return { ...vue, onMounted: (fn) => mounted.push(fn), onUnmounted: (fn) => unmounted.push(fn) };
    if (id === 'vue-router') return {
      useRoute: () => route,
      useRouter: () => ({ replace: async ({ query }) => { route.query = { ...query }; } }),
    };
    if (id === '@/api') return api;
    if (id === '@/api/twin') return { fetchDevices: async () => ({ items: [] }), fetchReminders: async () => ({ items: [] }) };
    if (id === '@/stores/playback') return { usePlaybackStore: () => playback };
    if (id === '@/services/overviewCharts') return overviewCharts;
    if (id === '@/services/mapAnalysis') return mapAnalysis;
    if (id === '@/services/mapColorModes') return mapColorModes;
    if (id.startsWith('@/components/')) return {};
    throw new Error(`Unexpected dependency: ${id}`);
  };
  runInNewContext(outputText, { module, exports: module.exports, require });
  const page = scope.run(() => module.exports.default.setup({}, { expose() {} }));
  const dispose = () => { unmounted.splice(0).forEach((fn) => fn()); scope.stop(); };
  t.after(dispose);
  mounted.forEach((fn) => fn());
  await flush();
  return { page, api, route, dispose, playback };
}

test('first visit without route selection picks a plot and shares it with playback', async (t) => {
  const { page, playback } = await pageFixture(t);
  assert.equal(page.selectedPlotId.value, 'A01');
  assert.equal(playback.selectedPlotId, 'A01');
  assert.equal(page.filters.observedAt, '2026-05-02');
});

test('change mode loads the previous day layer and keeps raw values for the inspector', async (t) => {
  const { page, api } = await pageFixture(t);
  const calls = [];
  api.fetchMapLayers = async (filters) => {
    calls.push(filters.observedAt);
    return filters.observedAt === '2026-05-01'
      ? layer(properties('A01', 40, '2026-05-01'), properties('B01', 45, '2026-05-01'))
      : layer(properties(), properties('B01'));
  };
  page.colorMode.value = 'change1';
  await flush();
  assert.ok(calls.includes('2026-05-01'));
  const labels = Object.fromEntries(page.recolored.value.collection.features.map((item) => [item.properties.plot_code, item.properties.value]));
  assert.deepEqual(labels, { A01: '+2 SPAD', B01: '−3 SPAD' });
  assert.equal(page.recolored.value.legendTitle, '叶绿素 · 较前一天');
  // "相对目标"只对田面水位开放
  assert.ok(!page.colorModeOptions.value.some((option) => option.value === 'target'));
  await page.handlePlotClick(page.recolored.value.collection.features[1].properties);
  await flush();
  assert.equal(page.selectedProperties.value.value, 42);
});

test('changing the shared playback date refreshes the map date', async (t) => {
  const { page, playback } = await pageFixture(t);
  playback.currentDate = '2026-05-01';
  await flush();
  assert.equal(page.filters.observedAt, '2026-05-01');
  page.filters.observedAt = '2026-05-02';
  await flush();
  assert.equal(playback.currentDate, '2026-05-02');
});

test('selected route plot refreshes its value, date and trend after filters change', async (t) => {
  const { page, api, route } = await pageFixture(t);
  await page.handlePlotClick(properties());
  assert.equal(route.query.plotId, 'A01');
  api.fetchMapLayers = async () => layer({ ...properties('A01', 6.5, '2026-05-01'), metric_code: 'ph', unit: '' });
  api.fetchPlotSeries = async ({ plotId, metricCode }) => seriesFor(plotId, metricCode, 6.5);
  page.filters.metricCode = 'ph';
  page.filters.observedAt = '2026-05-01';
  await flush();
  assert.equal(page.selectedProperties.value.value, 6.5);
  assert.equal(page.selectedProperties.value.observed_at, '2026-05-01');
  assert.equal(page.activeSeries.value.metric_code, 'ph');
  assert.equal(page.activeSeries.value.points[0].value, 6.5);
});

test('clearing during a pending detail request stops loading and ignores its response', async (t) => {
  const { page, api, route } = await pageFixture(t);
  const pending = deferred();
  api.fetchPlotSeries = () => pending.promise;
  const selection = page.handlePlotClick(properties());
  await flush();
  assert.equal(page.seriesLoading.value, true);
  page.clearSelection();
  await flush();
  assert.equal(page.seriesLoading.value, false);
  assert.equal(route.query.plotId, undefined);
  pending.resolve(seriesFor('A01'));
  await selection;
  assert.equal(page.series.value, undefined);
  assert.equal(page.selectedPlotId.value, '');
});

test('search clears an excluded plot and does not restore it when search is reset', async (t) => {
  const { page, route } = await pageFixture(t);
  await page.handlePlotClick(properties());
  page.plotKeyword.value = 'B01';
  await flush();
  assert.equal(page.filteredFeatureCollection.value.features.length, 1);
  assert.equal(page.selectedPlotId.value, '');
  assert.equal(page.summary.value, undefined);
  assert.equal(route.query.plotId, undefined);
  page.plotKeyword.value = '';
  await flush();
  assert.equal(page.selectedPlotId.value, '');
  await page.handlePlotClick(properties());
  page.plotKeyword.value = 'no-match';
  await flush();
  assert.equal(page.filteredFeatureCollection.value.features.length, 0);
  assert.equal(page.selectedPlotId.value, '');
});

test('changing region clears a plot outside the new layer and its URL selection', async (t) => {
  const { page, api, route } = await pageFixture(t);
  await page.handlePlotClick(properties());
  api.fetchMapLayers = async () => layer(properties('B01'));
  page.filters.region = 'west';
  await flush();
  assert.equal(page.selectedPlotId.value, '');
  assert.equal(route.query.plotId, undefined);
  assert.equal(page.seriesLoading.value, false);
});

test('new selection failure cannot retain the previous plot detail', async (t) => {
  const { page, api } = await pageFixture(t);
  await page.handlePlotClick(properties());
  api.fetchPlotSeries = async () => { throw new Error('offline'); };
  await page.handlePlotClick(properties('B01'));
  assert.equal(page.selectedPlotId.value, 'B01');
  assert.equal(page.summary.value, undefined);
  assert.equal(page.series.value, undefined);
  assert.equal(page.seriesLoading.value, false);
  assert.ok(page.error.value);
});

test('a failed layer refresh clears stale map and selection', async (t) => {
  const { page, api } = await pageFixture(t);
  await page.handlePlotClick(properties());
  api.fetchMapLayers = async () => { throw new Error('offline'); };
  page.filters.metricCode = 'ph';
  await flush();
  assert.equal(page.featureCollection.value.features.length, 0);
  assert.equal(page.selectedPlotId.value, '');
  assert.equal(page.series.value, undefined);
  assert.equal(page.loading.value, false);
});

test('late detail response cannot overwrite a newer selection', async (t) => {
  const { page, api } = await pageFixture(t);
  const pending = deferred();
  api.fetchPlotSeries = ({ plotId, metricCode }) => plotId === 'A01' ? pending.promise : Promise.resolve(seriesFor(plotId, metricCode, 58));
  const oldSelection = page.handlePlotClick(properties());
  await flush();
  await page.handlePlotClick(properties('B01', 58));
  pending.resolve(seriesFor('A01'));
  await oldSelection;
  assert.equal(page.series.value.plot_id, 'B01');
  assert.equal(page.activeSeries.value.points[0].value, 58);
});

test('unmount invalidates a pending detail request', async (t) => {
  const { page, api, dispose } = await pageFixture(t);
  const pending = deferred();
  api.fetchPlotSeries = () => pending.promise;
  const selection = page.handlePlotClick(properties());
  await flush();
  dispose();
  pending.resolve(seriesFor('A01'));
  await selection;
  assert.equal(page.series.value, undefined);
});

test('cross-page route selection loads and clearing preserves unrelated query parameters', async (t) => {
  const { page, route } = await pageFixture(t, { plotId: 'B01', context: 'demo' });
  assert.equal(page.selectedPlotId.value, 'B01');
  assert.equal(page.series.value.plot_id, 'B01');
  page.clearSelection();
  await flush();
  assert.equal(route.query.plotId, undefined);
  assert.equal(route.query.context, 'demo');
});

test('a pending map refresh cannot restore a manually cleared selection', async (t) => {
  const { page, api, route } = await pageFixture(t);
  await page.handlePlotClick(properties());
  const pending = deferred();
  api.fetchMapLayers = () => pending.promise;
  const refresh = page.loadMap();
  page.clearSelection();
  await flush();
  pending.resolve(layer(properties()));
  await refresh;
  assert.equal(page.selectedPlotId.value, '');
  assert.equal(page.seriesLoading.value, false);
  assert.equal(route.query.plotId, undefined);
});

test('removing the route selection during a pending map refresh also clears the inspector', async (t) => {
  const { page, api, route } = await pageFixture(t);
  await page.handlePlotClick(properties());
  const pending = deferred();
  api.fetchMapLayers = () => pending.promise;
  const refresh = page.loadMap();
  route.query = {};
  await flush();
  pending.resolve(layer(properties()));
  await refresh;
  assert.equal(page.selectedPlotId.value, '');
  assert.equal(page.selectedProperties.value, undefined);
});

test('a previous detail response is ignored as soon as the map starts refreshing', async (t) => {
  const { page, api } = await pageFixture(t);
  const detail = deferred();
  api.fetchPlotSeries = () => detail.promise;
  const selection = page.handlePlotClick(properties());
  const pendingMap = deferred();
  api.fetchMapLayers = () => pendingMap.promise;
  page.filters.metricCode = 'ph';
  await flush();
  detail.resolve(seriesFor('A01'));
  await selection;
  assert.equal(page.series.value, undefined);
  assert.equal(page.selectedProperties.value, undefined);
  api.fetchPlotSeries = async ({ plotId, metricCode }) => seriesFor(plotId, metricCode, 6.5);
  pendingMap.resolve(layer({ ...properties('A01', 6.5), metric_code: 'ph' }));
  await flush();
  assert.equal(page.activeSeries.value.metric_code, 'ph');
});
