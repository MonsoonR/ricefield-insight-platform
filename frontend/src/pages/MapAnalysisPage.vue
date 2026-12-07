<template>
  <div class="map-twin-workbench">
    <CommandBar title="地图孪生" description="空间对比：按读数、相对目标或变化量给地块着色，找出哪里偏、哪里在变；下方看单块田全季趋势与设备。" />

    <ErrorState v-if="error" :message="error" compact />

    <section class="map-twin-stage">
      <TwinMapPanel class="map-stage-surface">
        <div class="map-command-overlay">
          <Select v-model="filters.metricCode" :disabled="loading">
            <SelectTrigger class="map-toolbar__select">
              <SelectValue placeholder="选择指标" />
            </SelectTrigger>
            <SelectContent>
              <SelectGroup>
                <SelectItem v-for="metric in metricOptions" :key="metric.value" :value="metric.value">
                  {{ metric.label }}
                </SelectItem>
              </SelectGroup>
            </SelectContent>
          </Select>

          <div class="map-toolbar__modes" role="group" aria-label="着色方式">
            <button
              v-for="option in colorModeOptions"
              :key="option.value"
              type="button"
              :class="{ 'is-active': colorMode === option.value }"
              :title="option.hint"
              :aria-pressed="colorMode === option.value"
              @click="colorMode = option.value"
            >{{ option.label }}</button>
          </div>

          <Select v-model="filters.region" :disabled="loading">
            <SelectTrigger class="map-toolbar__select map-toolbar__select--region">
              <SelectValue placeholder="区域" />
            </SelectTrigger>
            <SelectContent>
              <SelectGroup>
                <SelectItem value="all">全部区域</SelectItem>
                <SelectItem value="east">试验一区</SelectItem>
                <SelectItem value="west">试验二区</SelectItem>
              </SelectGroup>
            </SelectContent>
          </Select>

          <input
            v-model="plotKeyword"
            class="map-toolbar__search"
            placeholder="搜索地块编号"
            aria-label="搜索地块编号"
          >
          <Button variant="outline" size="sm" :disabled="!selectedPlotId" @click="clearSelection">取消选择</Button>
          <!-- 图层随指标、区域、日期自动刷新；日期与回放统一在顶栏（U12）。 -->
          <span class="map-toolbar__hint">{{ loading ? '正在更新图层…' : toolbarHint }}</span>
        </div>
        <CesiumMapPanel
          title=""
          :feature-collection="recolored.collection"
          :loading="loading"
          :selected-plot-id="selectedPlotId"
          :height="620"
          :devices="devices"
          :legend="recolored.legend"
          :legend-title="recolored.legendTitle"
          :value-unit="recolored.valueUnit"
          @plot-click="handlePlotClick"
          @imagery-error="imageryError = $event"
        />
      </TwinMapPanel>

      <!-- 与驾驶舱共用同一个地块详情组件（U06）。 -->
      <aside class="map-inspector panel">
        <div v-if="!selectedProperties" class="map-inspector__empty">
          {{ loading ? '正在更新地图数据…' : '在地图上点击地块查看详情' }}
        </div>
        <PlotInspector
          v-else
          :feature="selectedProperties"
          :summary="summary"
          :water-series="waterSeries"
          :reminders="plotReminders"
          :current-date="filters.observedAt ?? ''"
          @open-profile="router.push(plotDetailRoute)"
          @select-reminder="router.push('/warnings')"
        />
      </aside>
    </section>

    <div v-if="imageryError" class="placeholder-banner">{{ imageryError }}</div>

    <!-- 下方：选中地块的着色指标趋势 + 设备状态（U07，取代旧的筛选摘要与关键指标表）。 -->
    <section class="map-analysis-dock">
      <ChartCard
        :title="`${selectedProperties?.plot_code ?? ''} ${currentMetricName} · 全季趋势`"
        :description="activeSeries?.target_band?.length ? '浅蓝带为生育期目标水位，竖线为当前日期。' : '竖线为当前日期；指标详情见地块画像。'"
        :loading="loading || seriesLoading"
        :empty="!selectedSeriesPoints.length"
        empty-text="选择地块后显示趋势"
      >
        <EChartView
          :option="plotTrendOption"
          :height="240"
          :save-name="`${selectedProperties?.plot_code ?? ''}_${currentMetricName}_${filters.observedAt ?? ''}`"
        />
      </ChartCard>

      <section class="map-devices panel">
        <header class="map-devices__head">
          <h3 class="section-title">设备状态</h3>
          <span>{{ onlineDevices }}/{{ devices.length }} 在线 · {{ filters.observedAt ?? '--' }}</span>
        </header>
        <ul class="map-devices__list">
          <li
            v-for="device in sortedDevices"
            :key="device.device_id"
            :class="{ 'is-selected': device.plot_id && device.plot_id === selectedPlotId, 'is-offline': device.status !== 'online' }"
          >
            <i class="map-devices__dot" />
            <strong>{{ device.device_code }}</strong>
            <span>{{ device.device_type === 'weather_station' ? '气象站' : '田间节点' }}</span>
            <span class="map-devices__status">{{ device.status === 'online' ? '在线' : device.status === 'fault' ? '故障' : '离线' }}</span>
            <span class="map-devices__battery">{{ device.battery_pct != null ? `电量 ${device.battery_pct}%` : '市电' }}</span>
          </li>
        </ul>
        <p class="map-devices__note">模拟设备。选中地块的节点排在最前并高亮。</p>
      </section>
    </section>
  </div>
</template>

<script setup lang="ts">
import type { EChartsOption } from 'echarts';
import { computed, onMounted, onUnmounted, reactive, ref, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';

import {
  fetchCurrentScenario,
  fetchDates,
  fetchMapLayers,
  fetchMetrics,
  fetchPlotSeries,
  fetchPlotSummary,
  getApiErrorMessage,
} from '@/api';
import { Button } from '@/components/ui/button';
import PlotInspector from '@/components/workbench/PlotInspector.vue';
import {
  Select,
  SelectContent,
  SelectGroup,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import {
  CesiumMapPanel,
  ChartCard,
  EChartView,
  ErrorState,
} from '@/components/base';
import {
  CommandBar,
  TwinMapPanel,
} from '@/components/workbench';
import { fetchDevices, fetchReminders } from '@/api/twin';
import { findFeatureByPlotId } from '@/services/mapAnalysis';
import { COLOR_MODE_OPTIONS, extremes, recolorFeatures, shiftDate, type MapColorMode } from '@/services/mapColorModes';
import { buildMetricLineOption, buildWaterLevelOption } from '@/services/overviewCharts';
import { usePlaybackStore } from '@/stores/playback';
import type {
  Device,
  MapFeatureCollection,
  MapFeatureProperties,
  MapLegend,
  Metric,
  MetricSeries,
  PlotSeriesResponse,
  PlotSummaryResponse,
  RegionCode,
  Reminder,
} from '@/types/api';

const emptyCollection: MapFeatureCollection = { type: 'FeatureCollection', features: [] };

const route = useRoute();
const router = useRouter();
const loading = ref(false);
const seriesLoading = ref(false);
const error = ref('');
const imageryError = ref('');
const metrics = ref<Metric[]>([]);
const dates = ref<string[]>([]);
const featureCollection = ref<MapFeatureCollection>(emptyCollection);
const selectedPlotId = ref('');
const selectedProperties = ref<MapFeatureProperties>();
const summary = ref<PlotSummaryResponse>();
const series = ref<PlotSeriesResponse>();
/** 地块详情需要的水位序列（含目标带）与当日提醒；着色指标不是水位时单独请求水位。 */
const waterSeries = ref<MetricSeries>();
const plotReminders = ref<Reminder[]>([]);
const plotKeyword = ref('');
const devices = ref<Device[]>([]);
const mapLegend = ref<MapLegend | null>(null);
const playback = usePlaybackStore();
const LEVEL_RANK: Record<string, number> = { info: 0, attention: 1, warning: 2, critical: 3 };
let suppressFilterReload = false;
let mapRequestId = 0;
let selectedPlotRequestId = 0;
let disposed = false;

const filters = reactive<{
  region: RegionCode;
  metricCode?: string;
  observedAt?: string;
}>({
  region: 'all',
  metricCode: undefined,
  observedAt: undefined,
});

const metricOptions = computed(() =>
  metrics.value.map((metric) => ({
    label: metric.metric_name,
    value: metric.metric_code,
    unit: metric.unit,
  })),
);
const currentMetric = computed(() => metrics.value.find((item) => item.metric_code === filters.metricCode));
const currentMetricName = computed(() => currentMetric.value?.metric_name ?? '指标');
const onlineDevices = computed(() => devices.value.filter((device) => device.status === 'online').length);
/** 选中地块的节点排最前，其余按离线优先、编号排序，方便一眼看到异常设备。 */
const sortedDevices = computed(() => [...devices.value].sort((a, b) => {
  const rank = (device: Device) => (device.plot_id && device.plot_id === selectedPlotId.value ? 0 : device.status !== 'online' ? 1 : 2);
  return rank(a) - rank(b) || a.device_code.localeCompare(b.device_code);
}));
const routePlotId = computed(() => {
  const value = route.query.plotId;
  const plotId = Array.isArray(value) ? value[0] : value;
  return typeof plotId === 'string' && plotId.trim() ? plotId : undefined;
});
const plotDetailRoute = computed(() => ({
  name: 'plot-detail',
  params: { plotId: selectedPlotId.value },
}));

const filteredFeatureCollection = computed<MapFeatureCollection>(() => {
  if (!plotKeyword.value.trim()) {
    return featureCollection.value;
  }
  const keyword = plotKeyword.value.trim().toLowerCase();
  return {
    type: 'FeatureCollection',
    features: featureCollection.value.features.filter((feature) =>
      [feature.properties.plot_id, feature.properties.plot_code, feature.properties.plot_name]
        .filter(Boolean)
        .some((value) => String(value).toLowerCase().includes(keyword)),
    ),
  };
});

/** 着色方式（地图孪生专有）：相对目标只对田面水位开放；变化模式需要对比日的同指标图层。 */
const colorMode = ref<MapColorMode>('value');
const compareCollection = ref<MapFeatureCollection | null>(null);
const compareDate = ref<string>();
let compareRequestId = 0;
const colorModeOptions = computed(() =>
  COLOR_MODE_OPTIONS.filter((option) => option.value !== 'target' || filters.metricCode === 'water_level'),
);
const recolored = computed(() => recolorFeatures(filteredFeatureCollection.value, colorMode.value, {
  legend: mapLegend.value,
  metricName: currentMetricName.value,
  unit: currentMetric.value?.unit ?? '',
  metricCode: filters.metricCode,
  previous: compareCollection.value,
}));
const toolbarHint = computed(() => {
  const base = `${filters.observedAt ?? '--'} · ${filteredFeatureCollection.value.features.length} 块`;
  const isChange = colorMode.value === 'change1' || colorMode.value === 'change7';
  if (isChange && !compareDate.value) return `${base} · 季节内无对比日`;
  const unit = currentMetric.value?.unit ?? '';
  const { high, low } = extremes(filteredFeatureCollection.value, colorMode.value, compareCollection.value);
  const fmt = (value: number) => `${isChange && value > 0 ? '+' : ''}${String(value).replace('-', '−')} ${unit}`.trim();
  if (colorMode.value === 'target') return high ? `${base} · 偏离最大 ${high.code}（${high.value > 0 ? '偏高' : '偏低'} ${Math.abs(high.value)} ${unit}）` : `${base} · 全部在目标内`;
  if (!high || !low) return base;
  const prefix = isChange ? `对比 ${compareDate.value?.slice(5)} · ` : '';
  return `${base} · ${prefix}最高 ${high.code} ${fmt(high.value)} · 最低 ${low.code} ${fmt(low.value)}`;
});

const activeSeries = computed<MetricSeries | undefined>(() =>
  series.value?.series.find((item) => item.metric_code === filters.metricCode),
);
const selectedSeriesPoints = computed(() =>
  [...(activeSeries.value?.points ?? [])].sort((a, b) => a.observed_at.localeCompare(b.observed_at)),
);
const plotTrendOption = computed<EChartsOption>(() => (activeSeries.value?.target_band?.length
  ? buildWaterLevelOption({ ...activeSeries.value, points: selectedSeriesPoints.value }, filters.observedAt)
  : plotTrendLineOption.value));

/** 非水位指标：与地块画像共用 buildMetricLineOption（改进思路 D）。 */
const plotTrendLineOption = computed<EChartsOption>(() => buildMetricLineOption(
  activeSeries.value ? { ...activeSeries.value, points: selectedSeriesPoints.value } : undefined,
  { currentDate: filters.observedAt, normalRange: currentMetric.value?.normal_range ?? null },
));

onMounted(() => {
  void initialize();
});

onUnmounted(() => {
  playback.pause();
  disposed = true;
  mapRequestId += 1;
  selectedPlotRequestId += 1;
});

watch(
  () => [filters.region, filters.metricCode, filters.observedAt],
  () => {
    if (suppressFilterReload) {
      return;
    }
    if (filters.observedAt && filters.observedAt !== playback.currentDate) {
      playback.setDate(filters.observedAt);
    }
    void loadMap();
  },
);

// 回放日期与驾驶舱共用：在其它页面或本页回放条改了日期，地图跟着切换。
watch(
  () => playback.currentDate,
  (date) => {
    if (date && date !== filters.observedAt && dates.value.includes(date)) {
      filters.observedAt = date;
    }
  },
);

watch(
  routePlotId,
  () => {
    if (!routePlotId.value) clearSelection();
    else if (!loading.value) selectRoutePlotFromCurrentLayer();
  },
);

watch(() => filters.metricCode, (code) => {
  if (colorMode.value === 'target' && code !== 'water_level') colorMode.value = 'value';
});

watch(() => [colorMode.value, filters.metricCode, filters.observedAt, filters.region], () => {
  void loadCompareLayer();
});

/** 变化模式：取对比日（前 1 天或前 7 天）的同指标图层；数值 / 相对目标模式不需要。 */
async function loadCompareLayer() {
  const requestId = ++compareRequestId;
  const days = colorMode.value === 'change1' ? 1 : colorMode.value === 'change7' ? 7 : 0;
  const date = days ? shiftDate(filters.observedAt, days, dates.value) : undefined;
  compareDate.value = date;
  if (!date || !filters.metricCode) {
    compareCollection.value = null;
    return;
  }
  try {
    const response = await fetchMapLayers({ region: filters.region, metricCode: filters.metricCode, observedAt: date });
    if (requestId === compareRequestId && !disposed) compareCollection.value = response.layers[0]?.feature_collection ?? null;
  } catch {
    if (requestId === compareRequestId) compareCollection.value = null;
  }
}

watch(plotKeyword, () => {
  if (selectedPlotId.value && !findFeatureByPlotId(filteredFeatureCollection.value, selectedPlotId.value)) {
    clearSelection();
  }
});

async function initialize() {
  loading.value = true;
  suppressFilterReload = true;
  try {
    const [metricData, dateData, scenario] = await Promise.all([fetchMetrics(), fetchDates(), fetchCurrentScenario()]);
    if (disposed) return;
    metrics.value = metricData.items;
    dates.value = dateData.items;
    if (!playback.seasonStart && dateData.items.length) {
      playback.initSeason({
        start: dateData.items[0],
        end: dateData.items[dateData.items.length - 1],
        defaultDate: scenario?.default_date ?? dateData.items[dateData.items.length - 1],
      });
    }
    filters.metricCode = metricData.items.some((item) => item.metric_code === 'water_level')
      ? 'water_level'
      : metricData.items[0]?.metric_code;
    filters.observedAt = playback.currentDate && dateData.items.includes(playback.currentDate)
      ? playback.currentDate
      : dateData.items[dateData.items.length - 1];
    await loadMap();
    if (!disposed && !routePlotId.value && !selectedPlotId.value) {
      selectDefaultPlot();
    }
  } catch (currentError) {
    if (!disposed) error.value = getApiErrorMessage(currentError, '地图筛选数据加载失败。');
  } finally {
    suppressFilterReload = false;
    if (!disposed) loading.value = false;
  }
}

async function loadMap() {
  if (!filters.metricCode || disposed) {
    return;
  }
  const requestId = ++mapRequestId;
  loading.value = true;
  error.value = '';
  selectedProperties.value = undefined;
  resetSelectedDetails();
  try {
    const response = await fetchMapLayers({
      region: filters.region,
      metricCode: filters.metricCode,
      observedAt: filters.observedAt,
    });
    if (requestId !== mapRequestId) {
      return;
    }

    featureCollection.value = response.layers[0]?.feature_collection ?? emptyCollection;
    mapLegend.value = response.legend ?? null;
    void loadDevices(requestId, filters.observedAt);
    if (selectRoutePlotFromCurrentLayer(true)) {
      return;
    }
    if (selectedPlotId.value) {
      const next = findFeatureByPlotId(filteredFeatureCollection.value, selectedPlotId.value);
      selectedProperties.value = next?.properties;
      if (next) {
        await loadSelectedPlot();
      } else {
        clearSelection();
      }
    }
  } catch (currentError) {
    if (requestId === mapRequestId) {
      featureCollection.value = emptyCollection;
      clearSelection();
      error.value = getApiErrorMessage(currentError, '地图图层加载失败，请检查 /api/map/layers。');
    }
  } finally {
    if (requestId === mapRequestId) {
      loading.value = false;
    }
  }
}

async function handlePlotClick(properties: MapFeatureProperties) {
  if (loading.value || disposed || !properties.plot_id) {
    return;
  }
  selectedPlotId.value = properties.plot_id;
  // 重新着色后标签里的 value 是文字，详情用原始图层的属性。
  selectedProperties.value = findFeatureByPlotId(featureCollection.value, properties.plot_id)?.properties ?? properties;
  playback.selectPlot(properties.plot_id);
  void syncPlotQuery(properties.plot_id);
  await loadSelectedPlot();
}

/** 首次进入且未指定地块时：沿用驾驶舱选中的地块，否则选提醒级别最高的地块，避免右侧空态。 */
function selectDefaultPlot() {
  const features = filteredFeatureCollection.value.features.map((feature) => feature.properties);
  const shared = features.find((item) => item.plot_id === playback.selectedPlotId);
  const ranked = [...features].sort((a, b) =>
    (LEVEL_RANK[b.max_reminder_level ?? ''] ?? -1) - (LEVEL_RANK[a.max_reminder_level ?? ''] ?? -1),
  );
  const target = shared ?? ranked[0];
  if (target?.plot_id) {
    void handlePlotClick(target);
  }
}

async function loadDevices(requestId: number, date?: string) {
  try {
    const response = await fetchDevices(date);
    if (requestId === mapRequestId && !disposed) {
      devices.value = response.items;
    }
  } catch {
    if (requestId === mapRequestId) devices.value = [];
  }
}

async function loadSelectedPlot() {
  if (!selectedPlotId.value || disposed) {
    return;
  }
  const requestId = ++selectedPlotRequestId;
  summary.value = undefined;
  series.value = undefined;
  error.value = '';
  seriesLoading.value = true;
  try {
    const plotId = selectedPlotId.value;
    const needWater = filters.metricCode !== 'water_level';
    const [summaryData, seriesData, waterData, reminderData] = await Promise.all([
      fetchPlotSummary(plotId, filters.observedAt),
      fetchPlotSeries({ plotId, metricCode: filters.metricCode }),
      needWater ? fetchPlotSeries({ plotId, metricCode: 'water_level' }) : Promise.resolve(undefined),
      fetchReminders({ plotId, date: filters.observedAt }),
    ]);
    if (requestId === selectedPlotRequestId) {
      summary.value = summaryData;
      series.value = seriesData;
      waterSeries.value = (waterData ?? seriesData).series.find((item) => item.metric_code === 'water_level');
      plotReminders.value = reminderData.items;
    }
  } catch (currentError) {
    if (requestId === selectedPlotRequestId) {
      error.value = getApiErrorMessage(currentError, '地块详情或趋势加载失败。');
    }
  } finally {
    if (requestId === selectedPlotRequestId) {
      seriesLoading.value = false;
    }
  }
}

function clearSelection() {
  selectedPlotId.value = '';
  selectedProperties.value = undefined;
  resetSelectedDetails();
  void syncPlotQuery(undefined);
}

function resetSelectedDetails() {
  selectedPlotRequestId += 1;
  summary.value = undefined;
  series.value = undefined;
  waterSeries.value = undefined;
  plotReminders.value = [];
  seriesLoading.value = false;
}

function selectRoutePlotFromCurrentLayer(forceRefresh = false) {
  if (!routePlotId.value) {
    return false;
  }

  const feature = findFeatureByPlotId(filteredFeatureCollection.value, routePlotId.value);
  if (!feature) {
    clearSelection();
    return false;
  }

  if (!forceRefresh && selectedPlotId.value === routePlotId.value && selectedProperties.value?.plot_id === routePlotId.value) {
    return true;
  }

  selectedPlotId.value = routePlotId.value;
  selectedProperties.value = feature.properties;
  void loadSelectedPlot();
  return true;
}

async function syncPlotQuery(plotId: string | undefined) {
  const currentPlotId = routePlotId.value;
  if (plotId === currentPlotId || (!plotId && !currentPlotId)) {
    return;
  }

  const nextQuery = { ...route.query };
  if (plotId) {
    nextQuery.plotId = plotId;
  } else {
    delete nextQuery.plotId;
  }
  await router.replace({ name: 'map-twin', query: nextQuery });
}
</script>

<style scoped>
.map-twin-workbench {
  display: grid;
  align-content: start;
  gap: 16px;
}

.map-twin-stage {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 280px;
  gap: 16px;
  align-items: stretch;
}

.map-stage-surface :deep(.map-panel__canvas) {
  border-radius: 0;
}

.map-toolbar__hint {
  margin-left: auto;
  color: var(--rf-text-muted);
  font-size: 12px;
  font-variant-numeric: tabular-nums;
}

.map-command-overlay {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 7px;
  width: 100%;
  max-width: 100%;
  border: 1px solid rgba(229, 236, 231, 0.72);
  border-radius: 8px;
  background: white;
  padding: 12px;

}

.map-toolbar__select {
  width: 168px;
  height: 34px;
  border-color: rgba(208, 213, 221, 0.72);
  background: rgba(255, 255, 255, 0.66);
  font-size: 12px;
}

.map-toolbar__select--date {
  width: 150px;
}

.map-toolbar__modes {
  display: inline-flex;
  height: 34px;
  padding: 2px;
  border: 1px solid rgba(208, 213, 221, 0.72);
  border-radius: 8px;
  background: var(--rf-bg);
}

.map-toolbar__modes button {
  padding: 0 10px;
  border: 0;
  border-radius: 6px;
  background: transparent;
  color: var(--rf-text-muted);
  cursor: pointer;
  font-size: 12px;
  white-space: nowrap;
}

.map-toolbar__modes button.is-active {
  background: white;
  box-shadow: 0 1px 2px rgba(16, 41, 31, 0.12);
  color: var(--rf-text);
  font-weight: 650;
}

.map-toolbar__select--region {
  width: 116px;
}

.map-toolbar__search {
  width: 140px;
  height: 34px;
  min-width: 0;
  border: 1px solid rgba(208, 213, 221, 0.72);
  border-radius: 8px;
  background: rgba(255, 255, 255, 0.66);
  color: var(--rf-text);
  font-size: 12px;
  outline: none;
  padding: 0 10px;
}

.map-toolbar__search:focus {
  border-color: color-mix(in srgb, var(--rf-primary) 42%, var(--rf-border));
  box-shadow: 0 0 0 2px rgba(8, 116, 67, 0.10);
}

.map-command-overlay :deep(button) {
  height: 34px;
  font-size: 12px;
}

.map-inspector {
  min-width: 0;
  padding: 14px;
  overflow: auto;
}

.map-inspector__empty {
  display: grid;
  min-height: 160px;
  place-items: center;
  border: 1px dashed var(--rf-border-soft);
  border-radius: var(--rf-radius);
  color: var(--rf-text-muted);
  font-size: 13px;
}

.map-devices {
  display: grid;
  align-content: start;
  gap: 10px;
  min-width: 0;
  padding: 16px;
}

.map-devices__head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 8px;
}

.map-devices__head span,
.map-devices__note {
  color: var(--rf-text-muted);
  font-size: 12px;
}

.map-devices__note {
  margin: 0;
}

.map-devices__list {
  display: grid;
  gap: 2px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.map-devices__list li {
  display: grid;
  grid-template-columns: 10px 64px 1fr auto 64px;
  align-items: center;
  gap: 8px;
  padding: 5px 8px;
  border-radius: var(--rf-radius);
  font-size: 12px;
}

.map-devices__list li span {
  color: var(--rf-text-muted);
}

.map-devices__list li.is-selected {
  background: var(--rf-primary-soft);
}

.map-devices__dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--rf-status-normal);
}

.map-devices__list li.is-offline .map-devices__dot {
  background: var(--rf-status-empty);
}

.map-devices__list li.is-offline .map-devices__status {
  color: var(--rf-status-warning);
  font-weight: 650;
}

.map-devices__battery {
  text-align: right;
}

.map-legend {
  display: grid;
  gap: 8px;
  min-width: 160px;
  border: 1px solid rgba(229, 236, 231, 0.72);
  border-radius: 8px;
  background: rgba(255, 255, 255, 0.72);
  box-shadow: none;
  padding: 10px;
  backdrop-filter: blur(14px);
}

.map-legend strong,
.map-legend span {
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--rf-text);
  font-size: 12px;
}

.map-legend i {
  width: 14px;
  height: 14px;
  border-radius: 3px;
}

.legend-good {
  background: var(--rf-status-normal);
}

.legend-warning {
  background: var(--rf-status-watch);
}

.legend-error {
  background: var(--rf-status-warning);
}

.legend-empty {
  background: var(--rf-status-empty);
}

.map-analysis-dock {
  display: grid;
  grid-template-columns: minmax(0, 1.35fr) minmax(300px, 0.65fr);
  gap: 10px;
  border-top: 1px solid var(--rf-border-soft);
  padding-top: 10px;
}


@media (max-width: 1000px) {
  .map-twin-stage,
  .map-analysis-dock {
    grid-template-columns: 1fr;
  }



  .map-inspector {
    max-height: none;
  }
}

@media (max-width: 720px) {
  .map-command-overlay {
    width: 100%;
  }

  .map-toolbar__select,
  .map-toolbar__select--date,
  .map-toolbar__select--region,
  .map-toolbar__search {
    width: 100%;
  }


}
</style>
