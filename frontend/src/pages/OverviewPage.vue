<script setup lang="ts">
import type { EChartsOption } from 'echarts';
import { ArrowUpRight, Map, RefreshCw, Search } from 'lucide-vue-next';
import { computed, onMounted, onBeforeUnmount, reactive, ref, watch } from 'vue';
import { fetchDates, fetchMapLayers, fetchMetrics, fetchPlotSeries, fetchScenarioOverview, fetchWarnings, getApiErrorMessage } from '@/api';
import { CesiumMapPanel, ChartCard, EChartView, EmptyState, ErrorState, LoadingState, PageContainer, SelectControl, StatusTag } from '@/components/base';
import { Button } from '@/components/ui/button';
import { buildOverviewTrend, selectOverviewPlot } from '@/services/overview';
import { buildMapTwinLocation, buildPlotDetailRequestPlan } from '@/services/pageLinkage';
import { formatMetricValue } from '@/utils/format';
import type { MapFeatureCollection, MapFeatureProperties, Metric, PlotSeriesResponse, RegionCode, ScenarioOverviewResponse, WarningItem } from '@/types/api';

const overview = ref<ScenarioOverviewResponse>();
const metrics = ref<Metric[]>([]);
const dates = ref<string[]>([]);
const warnings = ref<WarningItem[]>([]);
const collection = ref<MapFeatureCollection>({ type: 'FeatureCollection', features: [] });
const selectedId = ref('');
const series = ref<PlotSeriesResponse>();
const loading = ref(true);
const detailLoading = ref(false);
const error = ref('');
const detailError = ref('');
const ready = ref(false);
const keyword = ref('');
const days = ref('15');
const filters = reactive({ metricCode: undefined as string | undefined, observedAt: undefined as string | undefined, region: 'all' as RegionCode });
const regions = [{ label: '全部区域', value: 'all' }, { label: '试验一区', value: 'east' }, { label: '试验二区', value: 'west' }];
let mapRequest = 0;
let detailRequest = 0;
let disposed = false;

const metricOptions = computed(() => metrics.value.map((item) => ({ label: item.metric_name, value: item.metric_code })));
const dateOptions = computed(() => dates.value.map((date) => ({ label: date, value: date })));
const currentMetric = computed(() => metrics.value.find((item) => item.metric_code === filters.metricCode));
const visibleCollection = computed<MapFeatureCollection>(() => {
  const query = keyword.value.trim().toLowerCase();
  return { type: 'FeatureCollection', features: collection.value.features.filter(({ properties: p }) =>
    !query || [p.plot_code, p.plot_name, p.plot_id].some((value) => value?.toLowerCase().includes(query)),
  ) };
});
const selected = computed(() => visibleCollection.value.features.find((item) => item.properties.plot_id === selectedId.value)?.properties);
const mapLocation = computed(() => buildMapTwinLocation(selectedId.value));
const profileLocation = computed(() => buildPlotDetailRequestPlan(selectedId.value)?.routeLocation);
const activeSeries = computed(() => series.value?.series.find((item) => item.metric_code === filters.metricCode));
const trend = computed(() => buildOverviewTrend(activeSeries.value?.points ?? [], filters.observedAt ?? '', Number(days.value)));
const selectedWarnings = computed(() => warnings.value.filter((item) => item.plot_id === selectedId.value && item.observed_at <= (filters.observedAt ?? '')));
const recentWarnings = computed(() => [...warnings.value]
  .filter((item) => item.observed_at <= (filters.observedAt ?? '') && (filters.region === 'all' || item.region === (filters.region === 'east' ? '试验一区' : '试验二区')))
  .sort((a, b) => b.observed_at.localeCompare(a.observed_at)).slice(0, 6));
const stats = computed(() => [
  { label: '地块对象', value: overview.value?.scenario.plot_count ?? '—', note: '程序生成示例边界' },
  { label: '监测指标', value: overview.value?.scenario.metric_count ?? '—', note: '统一指标字典' },
  { label: '观测窗口', value: overview.value?.stat_cards.find((item) => item.label === '观测天数')?.value ?? '—', note: '天 · 完整场景' },
  { label: '质量预警', value: overview.value?.stat_cards.find((item) => item.label === '预警数量')?.value ?? '—', note: '条 · 完整场景' },
]);
const trendOption = computed<EChartsOption>(() => ({
  tooltip: { trigger: 'axis', confine: true },
  grid: { top: 24, right: 18, bottom: 30, left: 44 },
  xAxis: { type: 'category', boundaryGap: false, data: trend.value.map((point) => point.date.slice(5)), axisLine: { lineStyle: { color: '#dce5df' } }, axisTick: { show: false }, axisLabel: { color: '#748279', fontSize: 11 } },
  yAxis: { type: 'value', name: activeSeries.value?.unit || '', nameTextStyle: { color: '#748279', fontSize: 11 }, axisLabel: { color: '#748279', fontSize: 11 }, splitLine: { lineStyle: { color: '#edf1ee', type: 'dashed' } } },
  series: [{ name: currentMetric.value?.metric_name, type: 'line', data: trend.value.map((point) => point.value), connectNulls: false, smooth: false, symbolSize: 5, lineStyle: { width: 2, color: '#247452' }, itemStyle: { color: '#247452' }, areaStyle: { color: 'rgba(36,116,82,0.06)' } }],
}));

async function initialize() {
  loading.value = true;
  error.value = '';
  try {
    const [scene, metricData, dateData, warningData] = await Promise.all([fetchScenarioOverview(), fetchMetrics(), fetchDates(), fetchWarnings()]);
    if (disposed) return;
    overview.value = scene;
    metrics.value = metricData.items;
    dates.value = [...dateData.items].sort();
    warnings.value = warningData.items;
    filters.metricCode = scene.default_metric_code;
    filters.observedAt = scene.default_observed_at;
    await loadMap();
    ready.value = true;
  } catch (cause) {
    if (!disposed) error.value = getApiErrorMessage(cause, '场景加载失败，请重试。');
  } finally {
    if (!disposed) loading.value = false;
  }
}
async function loadMap() {
  const request = ++mapRequest;
  ++detailRequest;
  detailLoading.value = false;
  loading.value = true;
  error.value = '';
  series.value = undefined;
  try {
    const response = await fetchMapLayers(filters);
    if (disposed || request !== mapRequest) return;
    collection.value = response.layers[0]?.feature_collection ?? { type: 'FeatureCollection', features: [] };
    const next = selectOverviewPlot(visibleCollection.value.features, selectedId.value);
    selectedId.value = next?.properties.plot_id || '';
    if (next) await selectPlot(next.properties);
  } catch (cause) {
    if (request === mapRequest && !disposed) {
      collection.value = { type: 'FeatureCollection', features: [] };
      selectedId.value = '';
      error.value = getApiErrorMessage(cause, '地图数据加载失败，请重试。');
    }
  } finally {
    if (request === mapRequest && !disposed) loading.value = false;
  }
}
async function selectPlot(properties: MapFeatureProperties) {
  if (!properties.plot_id) return;
  const request = ++detailRequest;
  selectedId.value = properties.plot_id;
  detailLoading.value = true;
  detailError.value = '';
  series.value = undefined;
  try {
    const response = await fetchPlotSeries({ plotId: properties.plot_id, metricCode: filters.metricCode, endDate: filters.observedAt });
    if (!disposed && request === detailRequest) series.value = response;
  } catch (cause) {
    if (!disposed && request === detailRequest) detailError.value = getApiErrorMessage(cause, '地块趋势加载失败。');
  } finally {
    if (!disposed && request === detailRequest) detailLoading.value = false;
  }
}
watch(() => [filters.metricCode, filters.observedAt, filters.region], () => { if (ready.value) void loadMap(); });
watch(keyword, () => {
  if (loading.value) return;
  const next = selectOverviewPlot(visibleCollection.value.features, selectedId.value);
  if (next?.properties.plot_id === selectedId.value) return;
  ++detailRequest;
  selectedId.value = '';
  series.value = undefined;
  detailLoading.value = false;
  if (next) void selectPlot(next.properties);
});
onMounted(initialize);
onBeforeUnmount(() => { disposed = true; ++mapRequest; ++detailRequest; });
</script>

<template>
  <PageContainer title="场景驾驶舱" description="地块、指标与质量状态的空间总览">
    <template #actions>
      <Button variant="outline" as-child><RouterLink :to="mapLocation"><Map class="size-4" />进入地图<ArrowUpRight class="size-4" /></RouterLink></Button>
    </template>
    <ErrorState v-if="error" :message="error" compact />
    <Button v-if="error" variant="outline" class="self-start" @click="ready ? loadMap() : initialize()">重新加载</Button>

    <section class="overview-stats" aria-label="完整场景统计">
      <div v-for="item in stats" :key="item.label">
        <span>{{ item.label }}</span><strong>{{ item.value }}</strong><small>{{ item.note }}</small>
      </div>
    </section>

    <section class="overview-stage" aria-label="地块空间工作台">
      <div class="overview-map">
        <div class="overview-toolbar">
          <label><span>指标</span><SelectControl v-model="filters.metricCode" :options="metricOptions" :allow-empty="false" :disabled="!ready" /></label>
          <label><span>观测日期</span><SelectControl v-model="filters.observedAt" :options="dateOptions" :allow-empty="false" :disabled="!ready" /></label>
          <label><span>区域</span><SelectControl v-model="filters.region" :options="regions" :allow-empty="false" :disabled="!ready" /></label>
          <Button variant="ghost" size="icon" :disabled="loading" aria-label="刷新地图数据" @click="loadMap()"><RefreshCw class="size-4" :class="{ 'animate-spin': loading }" /></Button>
        </div>
        <CesiumMapPanel :feature-collection="visibleCollection" :selected-plot-id="selectedId" :loading="loading" :height="560" @plot-click="selectPlot">
          <template #legend>
            <div class="overview-legend"><span><i class="bg-[var(--rf-status-normal)]" />正常</span><span><i class="bg-[var(--rf-status-watch)]" />关注</span><span><i class="bg-[var(--rf-status-warning)]" />预警</span><span><i class="bg-[var(--rf-status-critical)]" />严重</span><span><i class="bg-[var(--rf-status-empty)]" />无数据</span></div>
          </template>
        </CesiumMapPanel>
        <div class="overview-map-footer"><span>程序生成示例边界</span><span>{{ visibleCollection.features.length }} 个地块 · {{ filters.observedAt || '加载中' }}</span></div>
      </div>

      <aside class="overview-inspector">
        <LoadingState v-if="loading" :height="320" />
        <template v-else-if="selected">
          <div class="flex items-start justify-between gap-2">
            <div><p class="text-xs text-[var(--rf-text-muted)]">{{ selected.region }}</p><h2 class="mt-2 text-xl font-semibold text-[var(--rf-primary-dark)]">{{ selected.plot_code }}</h2></div>
            <StatusTag :status="selected.quality_flag || 'no_data'" />
          </div>
          <p class="mt-2 text-xs text-[var(--rf-text-muted)]">{{ selected.plot_name }}</p>
          <div class="overview-value">
            <span>{{ currentMetric?.metric_name }}</span>
            <strong>{{ formatMetricValue(selected.value) }}<small>{{ selected.unit }}</small></strong>
            <p>观测日期 {{ selected.observed_at || '—' }}</p>
          </div>
          <dl class="overview-source">
            <div><dt>数据来源</dt><dd class="break-all">{{ selected.data_source_id || '—' }}</dd></div>
            <div><dt>观测批次</dt><dd class="break-all">{{ selected.batch_id || '—' }}</dd></div>
          </dl>
          <div class="border-t border-[var(--rf-border-soft)] pt-4">
            <h3 class="mb-3 flex items-center justify-between text-[13px] font-semibold">截至所选日期的质量预警<span class="font-normal text-[var(--rf-text-soft)]">{{ selectedWarnings.length }} 条</span></h3>
            <p v-if="!selectedWarnings.length" class="text-xs leading-6 text-[var(--rf-text-muted)]">当前地块暂无质量预警。</p>
            <p v-for="item in selectedWarnings.slice(0, 2)" :key="item.warning_id" class="mb-2 text-xs leading-6 text-[var(--rf-text-muted)]">{{ item.metric_name }} · {{ item.message }}</p>
          </div>
          <Button v-if="profileLocation" variant="outline" as-child class="mt-auto w-full"><RouterLink :to="profileLocation">查看地块画像<ArrowUpRight class="size-4" /></RouterLink></Button>
        </template>
        <EmptyState v-else description="选择地图上的地块查看观测与来源" compact />
      </aside>
    </section>

    <section class="overview-plots" aria-label="选择地块">
      <label class="overview-search"><Search class="size-4 shrink-0" /><input v-model="keyword" aria-label="搜索地块编号或名称" placeholder="查找地块" :disabled="loading" /></label>
      <div class="flex min-w-0 flex-wrap gap-2">
        <button v-for="feature in visibleCollection.features" :key="feature.properties.plot_id" type="button" :disabled="loading"
          class="overview-plot-button" :aria-pressed="feature.properties.plot_id === selectedId" @click="selectPlot(feature.properties)">
          {{ feature.properties.plot_code }}
        </button>
        <span v-if="!visibleCollection.features.length && !loading" class="self-center text-xs text-[var(--rf-text-muted)]">没有匹配地块</span>
      </div>
    </section>

    <section class="overview-analysis">
      <ChartCard :title="(currentMetric?.metric_name || '指标') + '趋势'" :description="selected ? selected.plot_code + ' · 截至 ' + filters.observedAt + '，缺失观测保留断点' : '选择地块后查看趋势'"
        :loading="detailLoading || loading" :error="detailError" :empty="!trend.length" :height="238">
        <template #extra><div class="w-[100px]"><SelectControl v-model="days" :allow-empty="false" :options="[{label: '近 7 次', value: '7'}, {label: '近 15 次', value: '15'}, {label: '近 30 次', value: '30'}]" /></div></template>
        <EChartView :option="trendOption" :height="238" />
      </ChartCard>
      <section class="overview-warnings">
        <header><div><h2>最近质量预警</h2><p>当前区域 · 截至所选日期 · 全部指标</p></div><RouterLink to="/warnings" class="text-xs text-[var(--rf-primary)]">查看全部<ArrowUpRight class="ml-1 inline size-3" /></RouterLink></header>
        <LoadingState v-if="loading && !ready" :height="238" />
        <EmptyState v-else-if="!recentWarnings.length" description="当前范围暂无质量预警" compact />
        <div v-else class="overflow-x-auto">
          <table class="w-full text-left text-xs"><thead><tr><th>观测日期</th><th>地块</th><th>指标</th><th>状态</th></tr></thead>
            <tbody><tr v-for="item in recentWarnings" :key="item.warning_id"><td>{{ item.observed_at }}</td><td><RouterLink :to="buildMapTwinLocation(item.plot_id)" class="font-medium text-[var(--rf-primary)]">{{ item.plot_code }}</RouterLink></td><td>{{ item.metric_name }}</td><td><StatusTag :status="item.warning_type" /></td></tr></tbody>
          </table>
        </div>
      </section>
    </section>
  </PageContainer>
</template>

<style scoped>
.overview-stats { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); padding:18px 0; border:1px solid var(--rf-border-soft); border-radius:8px; background:white; }
.overview-stats>div { display:grid; gap:6px; padding:0 24px; border-right:1px solid var(--rf-border-soft); }
.overview-stats>div:last-child { border:0; }
.overview-stats span { font-size:12px; color:var(--rf-text-muted); }
.overview-stats strong { font-size:28px; font-weight:600; line-height:1.2; color:var(--rf-primary-dark); font-variant-numeric:tabular-nums; }
.overview-stats small { font-size:11px; color:var(--rf-text-soft); }
.overview-stage { display:grid; grid-template-columns:minmax(0,1fr) 280px; gap:16px; align-items:stretch; }
.overview-map { min-width:0; overflow:hidden; border:1px solid var(--rf-border-soft); border-radius:8px; background:white; }
.overview-map :deep(.map-panel) { border:0; border-radius:0; }
.overview-toolbar { display:flex; flex-wrap:wrap; align-items:end; gap:10px; padding:12px; border-bottom:1px solid var(--rf-border-soft); }
.overview-toolbar label { display:flex; flex:1 1 130px; flex-direction:column; gap:5px; min-width:0; }
.overview-toolbar label>span { font-size:10px; color:var(--rf-text-muted); }
.overview-toolbar :deep(button[role=combobox]) { min-width:0; height:36px; min-height:36px; font-size:12px; }
.overview-legend { display:flex; flex-wrap:wrap; gap:10px; max-width:270px; font-size:11px; }
.overview-legend span { display:flex; align-items:center; gap:5px; }
.overview-legend i { width:7px; height:7px; border-radius:2px; }
.overview-map-footer { display:flex; flex-wrap:wrap; justify-content:space-between; gap:8px; padding:10px 14px; color:var(--rf-text-muted); font-size:10px; }
.overview-inspector { display:flex; min-width:0; flex-direction:column; gap:16px; border:1px solid var(--rf-border-soft); border-radius:8px; background:white; padding:22px; }
.overview-value { padding:20px 0; border-top:1px solid var(--rf-border-soft); border-bottom:1px solid var(--rf-border-soft); }
.overview-value>span,.overview-value p { font-size:11px; color:var(--rf-text-muted); }
.overview-value strong { display:block; margin:8px 0; font-size:34px; font-weight:600; color:var(--rf-primary-dark); font-variant-numeric:tabular-nums; }
.overview-value small { margin-left:8px; font-size:12px; font-weight:400; color:var(--rf-text-muted); }
.overview-source { display:grid; gap:14px; font-size:11px; }
.overview-source dt { margin-bottom:5px; color:var(--rf-text-soft); }
.overview-source dd { color:var(--rf-text-muted); line-height:1.7; }
.overview-plots { display:flex; flex-wrap:wrap; align-items:center; gap:16px; }
.overview-search { display:flex; width:172px; align-items:center; gap:8px; color:var(--rf-text-soft); }
.overview-search input { width:100%; min-width:0; padding:8px 0; background:transparent; font-size:12px; outline:none; }
.overview-search:focus-within { box-shadow:0 1px var(--rf-primary); }
.overview-plot-button { border:1px solid var(--rf-border-soft); border-radius:5px; background:white; padding:7px 13px; font-size:11px; color:var(--rf-text-muted); }
.overview-plot-button[aria-pressed=true] { border-color:var(--rf-primary); color:var(--rf-primary); background:var(--rf-primary-soft); }
.overview-plot-button:disabled { opacity:.5; }
.overview-analysis { display:grid; grid-template-columns:minmax(0,1fr) minmax(0,1fr); gap:16px; }
.overview-analysis :deep(button[role=combobox]) { min-width:0; }
.overview-warnings { min-width:0; border:1px solid var(--rf-border-soft); border-radius:8px; background:white; overflow:hidden; }
.overview-warnings header { display:flex; flex-wrap:wrap; justify-content:space-between; gap:12px; padding:16px; border-bottom:1px solid var(--rf-border-soft); }
.overview-warnings h2 { font-size:15px; font-weight:600; color:var(--rf-primary-dark); }
.overview-warnings header p { margin-top:5px; font-size:11px; color:var(--rf-text-soft); }
.overview-warnings th,.overview-warnings td { padding:12px 16px; white-space:nowrap; border-bottom:1px solid var(--rf-border-soft); }
.overview-warnings th { color:var(--rf-text-soft); font-weight:500; background:var(--rf-bg-subtle); }
@media(max-width:1199px) { .overview-stage { grid-template-columns:minmax(0,1fr) 250px; } .overview-inspector { padding:16px; } }
@media(max-width:900px) { .overview-stage,.overview-analysis { grid-template-columns:1fr; } }
@media(max-width:600px) { .overview-stats { grid-template-columns:repeat(2,minmax(0,1fr)); gap:20px 0; } .overview-stats>div { padding:0 16px; } .overview-stats>div:nth-child(2) { border:0; } }
</style>
