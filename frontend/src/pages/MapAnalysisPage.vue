<template>
  <div class="map-twin-workbench">
    <CommandBar title="Cesium 地图孪生" description="程序生成地块边界、指标着色、地块点击和趋势联动。" />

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

          <Select v-model="filters.observedAt" :disabled="loading">
            <SelectTrigger class="map-toolbar__select map-toolbar__select--date">
              <SelectValue placeholder="选择日期" />
            </SelectTrigger>
            <SelectContent>
              <SelectGroup>
                <SelectItem v-for="date in dates" :key="date" :value="date">
                  {{ date }}
                </SelectItem>
              </SelectGroup>
            </SelectContent>
          </Select>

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
          <Button :disabled="loading" size="sm" @click="loadMap">
            {{ loading ? '刷新中' : '刷新图层' }}
          </Button>
          <Button :disabled="loading || !filteredFeatureCollection.features.length" variant="outline" size="sm" @click="selectFirstPlot">定位首个</Button>
          <Button variant="outline" size="sm" @click="clearSelection">清除</Button>
        </div>
        <CesiumMapPanel
          title=""
          :feature-collection="filteredFeatureCollection"
          :loading="loading"
          :selected-plot-id="selectedPlotId"
          :height="560"
          @plot-click="handlePlotClick"
          @imagery-error="imageryError = $event"
        >
          <template #legend>
            <div class="map-legend">
              <strong>{{ currentMetricName }}</strong>
              <span><i class="legend-good" />有效数据</span>
              <span><i class="legend-warning" />临界/缺失</span>
              <span><i class="legend-error" />异常/错误</span>
              <span><i class="legend-empty" />无数据</span>
            </div>
          </template>
        </CesiumMapPanel>
      </TwinMapPanel>

      <InspectorPanel
        class="map-inspector"
        title="地块详情"
        :description="selectedPlotId ? '已选择地块' : '点击地图地块查看详情'"
      >
        <template #actions>
          <StatusBadge :status="selectedProperties?.quality_flag || selectedProperties?.status || 'no_data'" />
        </template>

        <div v-if="!selectedProperties" class="grid min-h-32 place-items-center rounded-md border border-dashed border-[var(--rf-border-soft)] text-sm text-[var(--rf-text-muted)]">
          {{ loading ? '正在更新地图数据…' : '尚未选择地块' }}
        </div>
        <template v-else>
          <div class="flex items-center justify-between gap-3 border-b border-[var(--rf-border-soft)] pb-4">
            <strong class="text-2xl font-semibold">{{ selectedProperties?.plot_code || selectedPlotId }}</strong>
            <span class="text-sm text-[var(--rf-text-muted)]">{{ selectedProperties?.region || summary?.plot.region || '--' }}</span>
          </div>
          <dl class="mt-4 grid gap-3">
            <div class="map-inspector-row">
              <dt>当前指标</dt>
              <dd class="m-0 text-right text-sm font-medium">{{ currentMetricName }}</dd>
            </div>
            <div class="map-inspector-row">
              <dt>当前值</dt>
              <dd class="m-0 text-right">
                <MetricValue label="指标值" :value="selectedProperties?.value" :unit="selectedProperties?.unit" />
              </dd>
            </div>
            <div class="map-inspector-row">
              <dt>观测日期</dt>
              <dd class="m-0 text-right text-sm font-medium">{{ selectedProperties?.observed_at || filters.observedAt || '--' }}</dd>
            </div>
            <div class="map-inspector-row">
              <dt>观测批次</dt>
              <dd class="m-0 text-right text-sm font-medium">{{ selectedProperties?.batch_id || '--' }}</dd>
            </div>
            <div class="map-inspector-row">
              <dt>数据来源</dt>
              <dd class="m-0 text-right text-sm font-medium">{{ selectedProperties?.data_source_id || '--' }}</dd>
            </div>
          </dl>
          <Button class="mt-4 w-full" @click="router.push(plotDetailRoute)">查看地块画像</Button>
        </template>
      </InspectorPanel>
    </section>

    <div v-if="imageryError" class="placeholder-banner">{{ imageryError }}</div>

    <section class="map-analysis-dock">
      <ChartCard title="当前地块趋势" :loading="loading || seriesLoading" :empty="!selectedSeriesPoints.length" empty-text="选择地块后显示趋势">
        <EChartView :option="plotTrendOption" :height="220" />
      </ChartCard>

      <DataPanel title="当前筛选摘要">
        <div class="grid grid-cols-2 gap-3">
          <MetricValue label="地块数量" :value="filteredFeatureCollection.features.length" />
          <MetricValue label="有效数据占比" :value="validRate" unit="%" />
          <MetricValue label="区域" :value="regionLabel" />
          <MetricValue label="日期" :value="filters.observedAt || '最新'" />
        </div>
      </DataPanel>
    </section>

    <DataPanel class="map-table-dock" title="关键指标表 · 最新快照" description="各指标最近一次观测及其批次、来源和质量状态，不随地图所选日期回溯。">
      <div v-if="seriesLoading" class="py-8 text-center text-sm text-muted-foreground">正在加载关键指标...</div>
      <div v-else-if="!summaryRows.length" class="py-8 text-center text-sm text-muted-foreground">选择地块后查看关键指标</div>
      <Table v-else>
        <TableHeader>
          <TableRow>
            <TableHead>指标</TableHead>
            <TableHead>最新值</TableHead>
            <TableHead>观测日期</TableHead>
            <TableHead>质量状态</TableHead>
            <TableHead>观测批次</TableHead>
            <TableHead>数据来源</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          <TableRow v-for="row in summaryRows" :key="row.id">
            <TableCell>{{ row.metric_name }}</TableCell>
            <TableCell>{{ formatMetricCell(row.value, row.unit) }}</TableCell>
            <TableCell>{{ row.observed_at }}</TableCell>
            <TableCell><StatusBadge :status="row.quality_flag" /></TableCell>
            <TableCell>{{ row.batch_id }}</TableCell>
            <TableCell>{{ row.data_source_id }}</TableCell>
          </TableRow>
        </TableBody>
      </Table>
    </DataPanel>
  </div>
</template>

<script setup lang="ts">
import type { EChartsOption } from 'echarts';
import { computed, onMounted, onUnmounted, reactive, ref, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';

import {
  fetchDates,
  fetchMapLayers,
  fetchMetrics,
  fetchPlotSeries,
  fetchPlotSummary,
  getApiErrorMessage,
} from '@/api';
import { Button } from '@/components/ui/button';
import {
  Select,
  SelectContent,
  SelectGroup,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import {
  CesiumMapPanel,
  ChartCard,
  EChartView,
  ErrorState,
} from '@/components/base';
import {
  CommandBar,
  DataPanel,
  InspectorPanel,
  MetricValue,
  StatusBadge,
  TwinMapPanel,
} from '@/components/workbench';
import { findFeatureByPlotId } from '@/services/mapAnalysis';
import type {
  MapFeatureCollection,
  MapFeatureProperties,
  Metric,
  MetricSeries,
  PlotSeriesResponse,
  PlotSummaryResponse,
  RegionCode,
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
const plotKeyword = ref('');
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
const regionLabel = computed(() => ({ all: '全部区域', east: '试验一区', west: '试验二区' }[filters.region]));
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

const activeSeries = computed<MetricSeries | undefined>(() =>
  series.value?.series.find((item) => item.metric_code === filters.metricCode),
);
const selectedSeriesPoints = computed(() =>
  [...(activeSeries.value?.points ?? [])].sort((a, b) => a.observed_at.localeCompare(b.observed_at)),
);
const validRate = computed(() => {
  const features = filteredFeatureCollection.value.features;
  if (!features.length) {
    return 0;
  }
  const valid = features.filter((feature) =>
    !feature.properties.quality_flag || feature.properties.quality_flag === 'normal',
  ).length;
  return Math.round((valid / features.length) * 1000) / 10;
});

const plotTrendOption = computed<EChartsOption>(() => ({
  tooltip: { trigger: 'axis' },
  grid: { top: 24, right: 18, bottom: 28, left: 42 },
  xAxis: { type: 'category', data: selectedSeriesPoints.value.map((point) => point.observed_at), boundaryGap: false },
  yAxis: { type: 'value', splitLine: { lineStyle: { color: '#edf2f0' } } },
  series: [{
    name: activeSeries.value?.metric_name ?? currentMetricName.value,
    type: 'line',
    smooth: true,
    symbolSize: 7,
    data: selectedSeriesPoints.value.map((point) => point.value),
    lineStyle: { width: 2.5, color: '#15905D' },
    itemStyle: { color: '#15905D' },
    areaStyle: { color: 'rgba(21, 144, 93, 0.10)' },
    markLine: filters.observedAt ? {
      symbol: 'none',
      label: { formatter: '当前日期', color: '#22513a' },
      lineStyle: { color: '#C58B04', type: 'dashed', width: 2 },
      data: [{ xAxis: filters.observedAt }],
    } : undefined,
  }],
}));

const summaryRows = computed(() =>
  (summary.value?.latest_observations ?? []).map((item) => ({
    ...item,
    id: `${item.metric_code}-${item.observed_at}`,
  })),
);

onMounted(() => {
  void initialize();
});

onUnmounted(() => {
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
    void loadMap();
  },
);

watch(
  routePlotId,
  () => {
    if (!routePlotId.value) clearSelection();
    else if (!loading.value) selectRoutePlotFromCurrentLayer();
  },
);

watch(plotKeyword, () => {
  if (selectedPlotId.value && !findFeatureByPlotId(filteredFeatureCollection.value, selectedPlotId.value)) {
    clearSelection();
  }
});

async function initialize() {
  loading.value = true;
  suppressFilterReload = true;
  try {
    const [metricData, dateData] = await Promise.all([fetchMetrics(), fetchDates()]);
    if (disposed) return;
    metrics.value = metricData.items;
    dates.value = dateData.items;
    filters.metricCode = metricData.items[0]?.metric_code;
    filters.observedAt = dateData.items[dateData.items.length - 1];
    await loadMap();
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
  selectedProperties.value = properties;
  void syncPlotQuery(properties.plot_id);
  await loadSelectedPlot();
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
    const [summaryData, seriesData] = await Promise.all([
      fetchPlotSummary(selectedPlotId.value),
      fetchPlotSeries({ plotId: selectedPlotId.value, metricCode: filters.metricCode }),
    ]);
    if (requestId === selectedPlotRequestId) {
      summary.value = summaryData;
      series.value = seriesData;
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

function selectFirstPlot() {
  const first = filteredFeatureCollection.value.features[0]?.properties;
  if (first?.plot_id) {
    void handlePlotClick(first);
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

function formatMetricCell(value: number | string | null | undefined, unit?: string | null) {
  if (value === null || value === undefined || value === '') {
    return '--';
  }
  return `${value}${unit ? ` ${unit}` : ''}`;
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
  max-height: none;
  overflow: auto;
}

.map-inspector-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  border-bottom: 1px solid var(--rf-border-soft);
  padding: 8px 0;
}

.map-inspector-row:last-child {
  border-bottom: 0;
}

.map-inspector-row dt {
  flex-shrink: 0;
  color: var(--rf-text-muted);
  font-size: 12px;
}

.map-inspector-row dd {
  min-width: 0;
  overflow-wrap: anywhere;
  color: var(--rf-text);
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

.map-analysis-dock :deep(.chart-card),
.map-table-dock {
  background: rgba(255, 255, 255, 0.70);
}

.map-table-dock :deep(table) {
  font-size: 12px;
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
