<script setup lang="ts">
import { ArrowUpRight, Map as MapIcon } from 'lucide-vue-next';
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue';
import { useRouter } from 'vue-router';

import { fetchMapLayers, fetchMetrics, fetchPlotSeries, fetchPlotSummary, fetchScenarioOverview, getApiErrorMessage } from '@/api';
import { fetchDevices, fetchGrowthStages, fetchReminders, fetchTimeline, fetchWeatherSeries } from '@/api/twin';
import { CesiumMapPanel, EChartView, ErrorState, LoadingState, ReportExportButton, ReportHeader, SelectControl } from '@/components/base';
import GrowthStageTimeline from '@/components/workbench/GrowthStageTimeline.vue';
import PlotInspector from '@/components/workbench/PlotInspector.vue';
import PlotListRail from '@/components/workbench/PlotListRail.vue';
import type { MapFeatureCollection, MapFeatureProperties } from '@/services/mapAnalysis';
import { buildWaterLevelOption, buildWeatherOption } from '@/services/overviewCharts';
import { buildMapTwinLocation } from '@/services/pageLinkage';
import { windowAround } from '@/services/playback';
import { buildExportFileName } from '@/services/reportExport';
import { usePlaybackStore } from '@/stores/playback';
import { onPrintModeChange } from '@/utils/printReport';
import type {
  Device,
  GrowthStageRecord,
  MapLayersResponse,
  Metric,
  MetricSeries,
  PlotSummaryResponse,
  Reminder,
  ScenarioOverviewResponse,
  TimelineResponse,
} from '@/types/api';
import { reminderLevelOrder, type ReminderLevelCode } from '@/utils/status';

const router = useRouter();
const playback = usePlaybackStore();

const ready = ref(false);
const loadingDay = ref(false);
const error = ref('');
const metrics = ref<Metric[]>([]);
const metricCode = ref('water_level');
const overview = ref<ScenarioOverviewResponse>();
const timeline = ref<TimelineResponse>();
const layer = ref<MapLayersResponse>();
const devices = ref<Device[]>([]);
const dayReminders = ref<Reminder[]>([]);
const weatherSeries = ref<MetricSeries[]>([]);
const summary = ref<PlotSummaryResponse>();
const waterSeries = ref<MetricSeries>();
const plotStages = ref<GrowthStageRecord[]>([]);
const stageCache = new Map<string, GrowthStageRecord[]>();
const mapWrapRef = ref<HTMLDivElement>();
const mapHeight = ref(420);
let daySeq = 0;
let plotSeq = 0;
let resizeObserver: ResizeObserver | undefined;

const metricOptions = computed(() =>
  metrics.value
    .filter((metric) => metric.priority === 'core' || metric.priority === 'auxiliary' || metric.priority === 'derived')
    .map((metric) => ({ label: metric.metric_name, value: metric.metric_code })),
);
const currentMetric = computed(() => metrics.value.find((metric) => metric.metric_code === metricCode.value));
const featureCollection = computed<MapFeatureCollection>(() =>
  (layer.value?.layers[0]?.feature_collection as MapFeatureCollection | undefined) ?? { type: 'FeatureCollection', features: [] },
);
const features = computed<MapFeatureProperties[]>(() => featureCollection.value.features.map((feature) => feature.properties));
const selectedFeature = computed(() => features.value.find((item) => item.plot_id === playback.selectedPlotId));
const selectedReminders = computed(() =>
  dayReminders.value.filter((item) => playback.selectedPlotId && item.affected_plot_ids.includes(playback.selectedPlotId)),
);
/** 已加载完成的日期。播放时请求有延迟，界面统一按这个日期展示，避免地图、列表、详情口径不一致。 */
const viewDate = computed(() => layer.value?.observed_at ?? playback.currentDate);
const chartWindow = computed(() =>
  viewDate.value
    ? windowAround(viewDate.value, 10, 4, playback.seasonStart, playback.seasonEnd)
    : undefined,
);
const waterChartSeries = computed<MetricSeries | undefined>(() => {
  if (!waterSeries.value || !chartWindow.value) return undefined;
  const { startDate, endDate } = chartWindow.value;
  const points = waterSeries.value.points.filter((point) => point.observed_at >= startDate && point.observed_at <= endDate);
  return { ...waterSeries.value, points };
});
// 底部两图高度只有 132 px，不画图例，改由标题说明颜色（改进思路 D）；打印时也沿用标题里的图例。
const printing = ref(false);
/** 列表与地图双向悬停联动（改进思路 G）。 */
const hoverPlotId = ref('');

/**
 * 布局（改进思路 F 进阶版）：默认"沉浸地图"——地图铺满主区，列表、详情、时间轴浮在地图上；
 * 可切回"分栏"。窄屏（≤ 1100 px）和打印时一律用分栏，保证可读与报告版式不变。选择记在本机浏览器。
 */
type LayoutMode = 'immersive' | 'columns';
const LAYOUT_KEY = 'rf-cockpit-layout';
function readLayout(): LayoutMode {
  try {
    return window.localStorage.getItem(LAYOUT_KEY) === 'columns' ? 'columns' : 'immersive';
  } catch {
    return 'immersive';
  }
}
const layoutMode = ref<LayoutMode>(readLayout());
const wideQuery = window.matchMedia('(min-width: 1101px)');
const wideScreen = ref(wideQuery.matches);
const onWideChange = (event: MediaQueryListEvent) => { wideScreen.value = event.matches; };
wideQuery.addEventListener('change', onWideChange);
const immersive = computed(() => layoutMode.value === 'immersive' && wideScreen.value && !printing.value);
/** 与下方样式中浮层尺寸一致：列表 228 + 边距 24，详情 320 + 24，时间轴 150 + 24。 */
const IMMERSIVE_PADDING = { top: 0, left: 252, right: 344, bottom: 174 };

function setLayout(mode: LayoutMode) {
  layoutMode.value = mode;
  try {
    window.localStorage.setItem(LAYOUT_KEY, mode);
  } catch {
    // 无法写入本地存储时只在本次会话生效。
  }
}

const timelineProps = computed(() => ({
  start: playback.seasonStart,
  end: playback.seasonEnd,
  currentDate: playback.currentDate,
  defaultDate: playback.defaultDate,
  baselineStages: timeline.value?.baseline_stages ?? [],
  plotStages: plotStages.value,
  plotLabel: selectedFeature.value?.plot_code ?? '选中地块',
  events: timeline.value?.events ?? [],
  reminderCounts: timeline.value?.reminder_counts ?? [],
  playing: playback.playing,
  speed: playback.speed,
}));
const timelineEvents = {
  seek: (date: string) => playback.setDate(date),
  step: (days: number) => playback.step(days),
  toggle: () => playback.toggle(),
  speed: (value: 1 | 2 | 4) => playback.setSpeed(value),
  reset: () => playback.resetToDefault(),
};
const waterOption = computed(() => buildWaterLevelOption(waterChartSeries.value, viewDate.value, false, false));
const weatherOption = computed(() => buildWeatherOption(weatherSeries.value, viewDate.value, false));
const reportFileName = computed(() => buildExportFileName(['驾驶舱报告', viewDate.value]));
const selectedCode = computed(() => selectedFeature.value?.plot_code ?? '');

const unregisterPrintMode = onPrintModeChange((active) => {
  printing.value = active;
});

onMounted(async () => {
  resizeObserver = new ResizeObserver(([entry]) => {
    mapHeight.value = Math.max(320, Math.floor(entry.contentRect.height));
  });
  await initialize();
});

// 地图容器在数据就绪后才渲染，出现时再开始监听尺寸。
watch(mapWrapRef, (element, previous) => {
  if (previous) resizeObserver?.unobserve(previous);
  if (element) resizeObserver?.observe(element);
});

onBeforeUnmount(() => {
  playback.pause();
  unregisterPrintMode();
  wideQuery.removeEventListener('change', onWideChange);
  resizeObserver?.disconnect();
  daySeq += 1;
  plotSeq += 1;
});

watch(() => [playback.currentDate, metricCode.value], () => {
  if (ready.value) void loadDay();
});

watch(() => playback.selectedPlotId, () => {
  if (ready.value) void loadPlot();
});

async function initialize() {
  error.value = '';
  try {
    const [first, metricList, timelineData] = await Promise.all([
      fetchScenarioOverview(),
      fetchMetrics(),
      fetchTimeline(),
    ]);
    metrics.value = metricList.items;
    timeline.value = timelineData;
    metricCode.value = first.default_metric_code || 'water_level';
    playback.initSeason({
      start: first.season?.start ?? timelineData.start_date,
      end: first.season?.end ?? timelineData.end_date,
      defaultDate: first.default_date ?? first.default_observed_at,
    });
    ready.value = true;
    await loadDay();
  } catch (currentError) {
    error.value = getApiErrorMessage(currentError, '驾驶舱数据加载失败。');
  }
}

async function loadDay() {
  const seq = ++daySeq;
  const date = playback.currentDate;
  const window = windowAround(date, 10, 4, playback.seasonStart, playback.seasonEnd);
  loadingDay.value = true;
  try {
    const [overviewData, layerData, deviceData, reminderData, weather] = await Promise.all([
      fetchScenarioOverview(undefined, date),
      fetchMapLayers({ metricCode: metricCode.value, observedAt: date }),
      fetchDevices(date),
      fetchReminders({ date }),
      fetchWeatherSeries({ startDate: window.startDate, endDate: window.endDate }),
    ]);
    if (seq !== daySeq) return;
    overview.value = overviewData;
    layer.value = layerData;
    devices.value = deviceData.items;
    dayReminders.value = reminderData.items;
    weatherSeries.value = weather.series;
    error.value = '';
    ensureSelection();
    await loadPlot();
  } catch (currentError) {
    if (seq === daySeq) error.value = getApiErrorMessage(currentError, '当日数据加载失败。');
  } finally {
    if (seq === daySeq) loadingDay.value = false;
  }
}

/** 当前选中地块不可见时，优先选提醒级别最高的地块，避免右侧空态。 */
function ensureSelection() {
  if (playback.selectedPlotId && features.value.some((item) => item.plot_id === playback.selectedPlotId)) return;
  const ranked = [...features.value].sort((a, b) => {
    const levelA = a.max_reminder_level ? reminderLevelOrder[a.max_reminder_level as ReminderLevelCode] : -1;
    const levelB = b.max_reminder_level ? reminderLevelOrder[b.max_reminder_level as ReminderLevelCode] : -1;
    return levelB - levelA || (b.open_reminder_count ?? 0) - (a.open_reminder_count ?? 0) || String(a.plot_code).localeCompare(String(b.plot_code));
  });
  playback.selectPlot(ranked[0]?.plot_id);
}

async function loadPlot() {
  const plotId = playback.selectedPlotId;
  const seq = ++plotSeq;
  if (!plotId) {
    summary.value = undefined;
    waterSeries.value = undefined;
    plotStages.value = [];
    return;
  }
  const date = viewDate.value;
  const window = windowAround(date, 10, 4, playback.seasonStart, playback.seasonEnd);
  try {
    const [summaryData, seriesData, stages] = await Promise.all([
      fetchPlotSummary(plotId, date),
      fetchPlotSeries({ plotId, metricCode: 'water_level', startDate: window.startDate, endDate: window.endDate }),
      stageCache.has(plotId) ? Promise.resolve(stageCache.get(plotId) ?? []) : fetchGrowthStages(plotId).then((data) => data.records),
    ]);
    if (seq !== plotSeq) return;
    stageCache.set(plotId, stages);
    summary.value = summaryData;
    waterSeries.value = seriesData.series[0];
    plotStages.value = stages;
  } catch (currentError) {
    if (seq === plotSeq) error.value = getApiErrorMessage(currentError, '地块详情加载失败。');
  }
}

function selectPlot(properties: MapFeatureProperties | string) {
  const plotId = typeof properties === 'string' ? properties : properties.plot_id;
  if (plotId) playback.selectPlot(plotId);
}

function openProfile(plotId: string) {
  if (plotId) void router.push(`/plot-detail/${encodeURIComponent(plotId)}`);
}

function openMap() {
  void router.push(playback.selectedPlotId ? buildMapTwinLocation(playback.selectedPlotId) : '/map-twin');
}

function openReminders() {
  void router.push('/warnings');
}
</script>

<template>
  <div class="cockpit" :class="{ 'cockpit--immersive': immersive }">
    <ReportHeader
      report-name="场景驾驶舱报告"
      :scenario-name="overview?.scenario.scenario_name"
      :date="viewDate"
      :data-mode="overview?.data_mode ?? overview?.scenario.data_mode"
      :plot-label="selectedCode ? `详情为 ${selectedCode}` : null"
    />
    <header class="cockpit__head">
      <!-- 日期、生育期、设备、提醒已在顶栏全局状态条，这里只留标题与操作（E）。 -->
      <div class="cockpit__title">
        <h1>场景驾驶舱</h1>
        <span class="cockpit__crop">{{ overview?.season?.crop ?? '' }} · {{ features.length }} 块试验田</span>
      </div>
      <div class="cockpit__chips">
        <!-- 打印时没有顶栏，状态信息改由这里的打印专用摘要给出。 -->
        <span class="print-only-inline cockpit__print-status">
          {{ playback.currentDate }} · 对照田 {{ overview?.baseline_stage?.stage_name ?? '--' }} · 设备 {{ overview?.device_summary ? `${overview.device_summary.online}/${overview.device_summary.total}` : '--' }} · 当日提醒 {{ overview?.reminder_summary?.open ?? 0 }} 条
        </span>
        <div v-if="wideScreen" class="cockpit__layout no-print" role="group" aria-label="驾驶舱布局">
          <button type="button" :class="{ 'is-active': layoutMode === 'immersive' }" title="地图铺满，列表、详情与时间轴浮在地图上" @click="setLayout('immersive')">沉浸地图</button>
          <button type="button" :class="{ 'is-active': layoutMode === 'columns' }" title="列表、地图、详情三栏并排" @click="setLayout('columns')">分栏</button>
        </div>
        <ReportExportButton :file-name="reportFileName" :disabled="!ready || loadingDay" />
        <button type="button" class="cockpit__map-link no-print" @click="openMap">
          <MapIcon :size="15" /> 进入地图 <ArrowUpRight :size="14" />
        </button>
      </div>
    </header>

    <div v-if="error && !ready" class="cockpit__error">
      <ErrorState :message="error" />
      <button type="button" class="cockpit__map-link" @click="initialize">重新加载</button>
    </div>
    <LoadingState v-else-if="!ready" text="正在加载数字孪生场景..." />

    <template v-else>
      <div class="cockpit__main">
        <aside class="cockpit__rail panel">
          <PlotListRail
            :items="features"
            :selected-plot-id="playback.selectedPlotId"
            :hover-plot-id="hoverPlotId"
            :metric-name="currentMetric?.metric_name ?? ''"
            :unit="currentMetric?.unit"
            @select="selectPlot"
            @hover="hoverPlotId = $event"
          />
        </aside>

        <div ref="mapWrapRef" class="cockpit__map">
          <CesiumMapPanel
            :height="mapHeight"
            :feature-collection="featureCollection"
            :loading="loadingDay && !features.length"
            :selected-plot-id="playback.selectedPlotId"
            :hover-plot-id="hoverPlotId"
            :frame-padding="immersive ? IMMERSIVE_PADDING : null"
            :devices="devices"
            :legend="layer?.legend"
            :legend-title="currentMetric?.metric_name"
            :value-unit="currentMetric?.unit"
            @plot-click="selectPlot"
            @plot-hover="hoverPlotId = $event"
          >
            <template #filters>
              <div class="cockpit__metric-wrap">
                <div class="cockpit__metric">
                  <span>着色指标</span>
                  <SelectControl v-model="metricCode" :options="metricOptions" :allow-empty="false" />
                </div>
              </div>
            </template>
          </CesiumMapPanel>
        </div>

        <aside class="cockpit__inspector panel">
          <PlotInspector
            :feature="selectedFeature"
            :summary="summary"
            :water-series="waterSeries"
            :reminders="selectedReminders"
            :current-date="viewDate"
            :max-reminders="2"
            @open-profile="openProfile"
            @select-reminder="openReminders"
          />
        </aside>

        <!-- 沉浸布局：时间轴作为浮层压在地图底部（改进思路 F 进阶版）。 -->
        <section v-if="immersive" class="cockpit__float-timeline panel">
          <GrowthStageTimeline v-bind="timelineProps" v-on="timelineEvents" />
        </section>
      </div>

      <section class="cockpit__dock panel">
        <GrowthStageTimeline v-if="!immersive" v-bind="timelineProps" v-on="timelineEvents" />
        <div class="cockpit__charts">
          <div>
            <h3>{{ selectedFeature?.plot_code ?? '--' }} 田面水位 <small><i class="legend-swatch legend-swatch--water" />水位 <i class="legend-swatch legend-swatch--band" />目标区间</small></h3>
            <EChartView :option="waterOption" :height="132" :save-name="`${selectedCode}_田面水位_${viewDate ?? ''}`" />
          </div>
          <div>
            <h3>气象站 <small><i class="legend-swatch legend-swatch--temp" />日均气温 <i class="legend-swatch legend-swatch--rain" />降水 <i class="legend-swatch legend-swatch--cold" />17 °C 冷害线</small></h3>
            <EChartView :option="weatherOption" :height="132" :save-name="`气象站_气温降水_${viewDate ?? ''}`" />
          </div>
        </div>
      </section>
    </template>
  </div>
</template>

<style scoped>
.cockpit {
  display: grid;
  grid-template-rows: auto minmax(0, 1fr) auto;
  gap: 12px;
  /* 扣掉顶栏和主区上下内边距（lg 下各 24px），1440×900 下正好一屏不出现页面滚动。 */
  height: calc(100vh - var(--rf-header-height) - 48px);
  min-height: 720px;
}

.cockpit__head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

.cockpit__title {
  display: flex;
  align-items: baseline;
  gap: 10px;
}

.cockpit__title h1 {
  margin: 0;
  color: var(--rf-primary-dark);
  font-size: 22px;
  font-weight: 700;
}

.cockpit__crop {
  color: var(--rf-text-muted);
  font-size: 13px;
}

.cockpit__chips {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}

.cockpit__print-status {
  color: var(--rf-text);
  font-size: 12px;
}

.cockpit__map-link {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 6px 12px;
  border: 1px solid var(--rf-primary);
  border-radius: var(--rf-radius);
  background: var(--rf-primary);
  color: #fff;
  cursor: pointer;
  font-size: 13px;
  font-weight: 650;
}

.cockpit__error {
  display: grid;
  grid-row: 2 / -1;
  align-content: start;
  justify-items: start;
  gap: 12px;
}

.cockpit__main {
  display: grid;
  grid-template-columns: 220px minmax(0, 1fr) 320px;
  gap: 12px;
  min-height: 0;
}

.cockpit__rail,
.cockpit__inspector {
  min-height: 0;
  padding: 12px;
  overflow: hidden;
}

.cockpit__rail > *,
.cockpit__inspector > * {
  height: 100%;
}

.cockpit__map {
  min-width: 0;
  min-height: 0;
}

.cockpit__metric-wrap {
  display: flex;
  justify-content: center;
  pointer-events: none;
}

.cockpit__metric-wrap > * {
  pointer-events: auto;
}

.cockpit__metric {
  display: grid;
  gap: 4px;
  width: 180px;
  padding: 8px 10px;
  border-radius: var(--rf-radius-lg);
  background: rgba(255, 255, 255, 0.94);
  box-shadow: var(--rf-shadow-overlay);
  font-size: 12px;
}

.cockpit__metric span {
  color: var(--rf-text-muted);
}

.cockpit__dock {
  display: grid;
  grid-template-columns: minmax(0, 1.25fr) minmax(0, 1fr);
  gap: 16px;
  padding: 12px 14px;
}

.cockpit__charts {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.cockpit__charts h3 {
  margin: 0;
  color: var(--rf-text);
  font-size: 13px;
  font-weight: 650;
}

.cockpit__charts h3 small {
  margin-left: 6px;
  color: var(--rf-text-muted);
  font-size: 11px;
  font-weight: 400;
}

.legend-swatch {
  display: inline-block;
  width: 12px;
  height: 3px;
  margin: 0 3px 0 6px;
  vertical-align: middle;
  border-radius: 2px;
}

.legend-swatch--water { background: #2b7fb8; }
.legend-swatch--band { height: 8px; background: rgba(43, 127, 184, 0.25); }
.legend-swatch--temp { background: #d9622b; }
.legend-swatch--rain { width: 6px; height: 8px; background: #8cc3df; }
.legend-swatch--cold { border-top: 1px dashed #3b7bbf; background: none; }

/* 布局切换按钮 */
.cockpit__layout {
  display: inline-flex;
  overflow: hidden;
  border: 1px solid var(--rf-border);
  border-radius: var(--rf-radius);
  background: var(--rf-surface);
}

.cockpit__layout button {
  padding: 6px 10px;
  border: 0;
  background: transparent;
  color: var(--rf-text-muted);
  cursor: pointer;
  font-size: 12px;
}

.cockpit__layout button.is-active {
  background: var(--rf-bg);
  color: var(--rf-text);
  font-weight: 650;
}

/*
 * 沉浸地图布局（改进思路 F 进阶版）：地图铺满主区，地块列表、详情与时间轴以半透明浮层叠在地图上；
 * 下方只留两张图。只在宽屏且非打印时生效（:not(.rf-print)），打印仍用分栏版式。
 */
html:not(.rf-print) .cockpit--immersive .cockpit__main {
  position: relative;
  display: block;
  min-height: 0;
  overflow: hidden;
  border-radius: var(--rf-radius-map);
}

html:not(.rf-print) .cockpit--immersive .cockpit__map {
  position: absolute;
  inset: 0;
}

html:not(.rf-print) .cockpit--immersive .cockpit__map :deep(.map-panel) {
  border: 0;
  border-radius: 0;
}

html:not(.rf-print) .cockpit--immersive .cockpit__rail,
html:not(.rf-print) .cockpit--immersive .cockpit__inspector,
html:not(.rf-print) .cockpit--immersive .cockpit__float-timeline {
  position: absolute;
  z-index: 4;
  border: 1px solid rgba(255, 255, 255, 0.6);
  background: rgba(255, 255, 255, 0.9);
  box-shadow: var(--rf-shadow-overlay);
  backdrop-filter: blur(8px);
}

/* 列表与详情占满高度，时间轴只浮在两者之间的地图底部。 */
html:not(.rf-print) .cockpit--immersive .cockpit__rail {
  top: 12px;
  bottom: 12px;
  left: 12px;
  width: 228px;
}

html:not(.rf-print) .cockpit--immersive .cockpit__inspector {
  top: 12px;
  right: 12px;
  bottom: 12px;
  width: 320px;
}

html:not(.rf-print) .cockpit--immersive .cockpit__float-timeline {
  right: 344px;
  bottom: 12px;
  left: 252px;
  height: 150px;
  padding: 10px 14px;
  overflow: hidden;
}

html:not(.rf-print) .cockpit--immersive .cockpit__float-timeline :deep(.timeline__note) {
  display: none;
}

/* 沉浸布局下地图可见区域较小：图例只留色带与刻度，"无数据 / 缺失 / 异常"的说明见分栏布局与地图孪生页。 */
html:not(.rf-print) .cockpit--immersive .cockpit__map :deep(.ramp-legend__extra) {
  display: none;
}

html:not(.rf-print) .cockpit--immersive .cockpit__dock {
  grid-template-columns: 1fr;
}

@media (max-width: 1280px) {
  .cockpit__dock {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 1100px) {
  .cockpit {
    height: auto;
    min-height: 0;
  }

  .cockpit__main {
    grid-template-columns: 1fr;
  }

  .cockpit__map {
    order: -1;
    height: 420px;
  }

  .cockpit__rail,
  .cockpit__inspector {
    overflow: visible;
  }

  .cockpit__charts {
    grid-template-columns: 1fr;
  }
}

/* 打印版式（A4 横向约 1050px 宽）：页眉 → 地图 + 详情 → 时间轴 → 两张图；地块列表不打印（地图标签已有各地块值）。 */
html.rf-print .cockpit {
  display: block;
  height: auto;
  min-height: 0;
}

html.rf-print .cockpit__head {
  margin-bottom: 8px;
}


html.rf-print .cockpit__main {
  grid-template-columns: minmax(0, 1fr) 300px;
  align-items: start;
  gap: 10px;
}

html.rf-print .cockpit__rail {
  display: none;
}

html.rf-print .cockpit__map {
  order: 0;
  height: auto;
}

/* 地图快照限高，保证"页眉 + 地图 + 详情"落在第一页。 */
html.rf-print .cockpit__map :deep(.map-panel__snapshot[src]) {
  width: auto;
  max-width: 100%;
  max-height: 130mm;
  margin: 0 auto;
}

html.rf-print .cockpit__inspector {
  overflow: visible;
  zoom: 0.8;
}

html.rf-print .cockpit__dock {
  grid-template-columns: 1fr;
  margin-top: 10px;
  break-before: page;
}

html.rf-print .cockpit__charts {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

/* 第二页空间充裕，打印时两张图加高（图表在进入打印模式时按新尺寸重绘）。 */
html.rf-print .cockpit__charts :deep(.echart-view) {
  height: 240px !important;
}
</style>
