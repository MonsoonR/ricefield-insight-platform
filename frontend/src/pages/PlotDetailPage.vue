<template>
  <PageContainer
    :title="pageTitle"
    description="全面了解单个地块的基础信息、指标状态与变化趋势。"
  >
    <template #actions>
      <ReportExportButton :file-name="reportFileName" :disabled="!summary || loading" />
      <Button variant="outline" class="no-print" @click="returnToMap">
        <RollbackOutlined />
        返回地图
      </Button>
    </template>

    <ReportHeader
      report-name="地块画像报告"
      :scenario-name="scenario?.scenario_name"
      :date="asOfDate || latestDate"
      :data-mode="scenario?.data_mode"
      :plot-label="summary ? `${summary.plot.plot_code} ${summary.plot.plot_name ?? ''}`.trim() : null"
    />

    <section v-if="plotNotFound" class="plot-empty panel">
      <EmptyState compact description="未找到对应地块，请返回地图选择一个可用地块。" />
      <Button @click="returnToMap">
        <EnvironmentOutlined />
        返回地图
      </Button>
    </section>

    <ErrorState v-else-if="error" :message="error" compact />

    <section v-if="summary" class="plot-summary panel">
      <div class="plot-summary__identity">
        <div class="plot-summary__id">
          <strong>{{ summary.plot.plot_code }}</strong>
          <span
            v-if="dayReminderLevel"
            class="plot-summary__alert"
            :style="{ color: dayReminderMeta.color, background: dayReminderMeta.background, borderColor: dayReminderMeta.border }"
            :title="`${asOfDate || '季末'} 仍在触发的提醒`"
          >当日{{ dayReminderMeta.label }} · {{ dayReminders.length }} 条</span>
          <span v-else class="plot-summary__calm">当日无提醒</span>
        </div>
        <h2>{{ summary.plot.plot_name || summary.plot.plot_code }}</h2>
        <span class="plot-summary__region">
          <EnvironmentOutlined />
          {{ summary.plot.region || '--' }}
        </span>
      </div>
      <div class="plot-summary__facts">
        <div v-for="fact in summaryFacts" :key="fact.label" class="plot-summary__fact">
          <span>{{ fact.label }}</span>
          <strong :title="fact.value">{{ fact.value }}</strong>
        </div>
      </div>
      <div class="plot-summary__actions no-print">
        <Button as-child>
          <RouterLink :to="mapTwinLocation">
            <AimOutlined />
            定位到地图
          </RouterLink>
        </Button>
      </div>
    </section>

    <section v-if="growth" class="plot-growth panel">
      <header class="plot-growth__header">
        <div>
          <h3 class="section-title">生育进度</h3>
          <p class="section-subtitle">
            自插秧日 {{ growth.transplant_date ?? '--' }} 起累计有效积温（基准 10 °C）；色块为按积温估计的生育期，截至 {{ asOfDate || '季末' }}。
          </p>
        </div>
        <dl class="plot-growth__facts">
          <div><dt>当前生育期</dt><dd>{{ summary?.current_stage_name ?? '--' }}</dd></div>
          <div><dt>预计抽穗</dt><dd>{{ growth.expected_heading_date ?? '--' }}</dd></div>
          <div><dt>预计成熟</dt><dd>{{ growth.expected_maturity_date ?? '--' }}</dd></div>
        </dl>
      </header>
      <EChartView :option="growthOption" :height="200" :save-name="`${summary?.plot.plot_code ?? ''}_生育进度_${asOfDate || '季末'}`" />
    </section>

    <div class="plot-water-row">
      <section class="plot-water panel">
        <header class="plot-trend__header">
          <div>
            <h3 class="section-title">水分管理 · 田面水位与目标区间</h3>
            <p class="section-subtitle">浅蓝带为当前生育期目标水位，棕色虚线为田面（0 cm）；三角、方块等标记为复水、排水、晒田等农事。</p>
          </div>
          <div class="plot-trend__range no-print">
            <ToggleGroup
              type="single"
              variant="outline"
              size="sm"
              :model-value="trendRange"
              class="plot-trend__range-toggle"
              @update:model-value="handleTrendRangeUpdate"
            >
              <ToggleGroupItem
                v-for="option in trendRangeOptions"
                :key="option.value"
                :value="option.value"
                class="data-[state=on]:bg-[var(--rf-primary)] data-[state=on]:text-white"
              >
                {{ option.label }}
              </ToggleGroupItem>
            </ToggleGroup>
          </div>
        </header>
        <EmptyState v-if="!loading && waterPoints.length === 0" compact description="暂无水位数据" />
        <EChartView v-else :option="waterOption" :height="300" :save-name="`${summary?.plot.plot_code ?? ''}_田面水位_${asOfDate || latestDate}`" />
      </section>

      <section class="plot-trend panel">
        <header class="plot-trend__header">
          <h3 class="section-title">其他指标<span class="print-only-inline"> · {{ selectedTrendLabel }}</span></h3>
          <div class="plot-trend__select no-print">
            <SelectControl
              v-model="selectedTrendMetric"
              :options="trendMetricOptions"
              :allow-empty="false"
              placeholder="选择指标"
            />
          </div>
        </header>
        <EmptyState v-if="!loading && trendPoints.length === 0" compact description="暂无趋势数据" />
        <EChartView v-else :option="trendLineOption" :height="260" :save-name="trendSaveName" />
        <p class="plot-history__note">时间范围与左侧水位图一致；浅绿带为读数合理范围（超出视为读数异常，不代表农艺上合适）。</p>
      </section>
    </div>

    <section class="plot-metrics panel">
      <header class="plot-metrics__header">
        <h3 class="section-title">指标快照</h3>
        <span class="section-subtitle">截至 {{ latestDate }} 的最近一次观测；变化为与前一次观测的差值；只有读数异常时才标出</span>
      </header>
      <EmptyState v-if="!loading && metricSnapshots.length === 0" compact description="当前地块暂无指标数据" />
      <div v-else class="metric-groups">
        <div v-for="group in snapshotGroups" :key="group.key" class="metric-group" :class="`metric-group--${group.key}`">
          <h4>{{ group.label }}<small>{{ group.note }}</small></h4>
          <div class="metric-grid">
            <article
              v-for="item in group.items"
              :key="item.metric_code"
              class="metric-snap"
              :class="{ 'metric-snap--flagged': item.quality_flag !== 'normal' && item.quality_flag !== 'empty' }"
            >
              <header>
                <span class="metric-snap__name">{{ item.metric_name }}</span>
                <StatusTag v-if="item.quality_flag !== 'normal' && item.quality_flag !== 'empty'" :status="item.quality_flag" />
              </header>
              <div class="metric-snap__value">
                <strong>{{ formatMetricValue(item.value) }}</strong>
                <small v-if="item.value !== null && item.value !== undefined">{{ item.unit }}</small>
              </div>
              <div class="metric-snap__change">
                <span v-if="item.change.direction !== 'none'">较前次 {{ item.change.text }}</span>
                <span v-if="item.observedAt !== latestDate.slice(5)" :title="`最近一次观测在 ${item.observedAt}`">{{ item.observedAt }} 测</span>
              </div>
            </article>
          </div>
        </div>
      </div>
    </section>

    <div class="plot-bottom-grid">
      <DataTable
        title="观测批次记录"
        description="当前地块最近的观测批次与数据质量情况。"
        :columns="batchColumns"
        :data-source="batchRows"
        :loading="loading"
        row-key="id"
        :pagination="{ pageSize: 6 }"
        empty-text="当前地块暂无观测记录"
      >
        <template #bodyCell="{ column, record }">
          <template v-if="column.key === 'quality_flag'">
            <StatusTag :status="record.quality_flag as string" quiet />
          </template>
          <template v-if="column.key === 'data_source_id'">
            {{ sourceLabel(record.data_source_id as string | null | undefined) }}
          </template>
        </template>
      </DataTable>

      <section class="warnings-panel panel">
        <header class="warnings-panel__header">
          <h3 class="section-title">提醒历史</h3>
          <RouterLink to="/warnings" class="rf-action-link no-print">预警提醒页</RouterLink>
        </header>
        <p class="plot-history__summary">
          截至 {{ asOfDate || '季末' }} 共 {{ plotReminders.length }} 条：
          <span v-for="(count, category) in reminderCountsByCategory" :key="category">
            {{ reminderCategoryLabel[category as ReminderCategoryCode] ?? category }} {{ count }}
          </span>
        </p>
        <EmptyState v-if="plotReminders.length === 0" compact description="该地块暂无提醒" />
        <div v-else class="plot-history__list">
          <ReminderCard v-for="item in plotReminders.slice(0, 8)" :key="item.reminder_id" :reminder="item" compact />
        </div>
        <p class="plot-history__note">提醒由可解释规则生成，只作提示，需结合田间实际确认。</p>
      </section>

      <section class="plot-note-panel panel">
        <h3 class="section-title">农事事件</h3>
        <p class="plot-history__summary">
          复水 {{ routineCounts.irrigation }} 次 · 排水 {{ routineCounts.drainage }} 次（日常操作已标在水位图上）
        </p>
        <EmptyState v-if="keyEvents.length === 0" compact description="暂无关键农事记录" />
        <ol v-else class="plot-events">
          <li v-for="event in keyEvents" :key="event.event_id">
            <time>{{ event.started_at.slice(5, 10) }}</time>
            <div>
              <strong>{{ event.event_name }}</strong>
              <span>{{ event.description }}</span>
            </div>
          </li>
        </ol>
        <p class="plot-history__note">来源：模拟农事记录（Mock）</p>
      </section>
    </div>
  </PageContainer>
</template>

<script setup lang="ts">
import {
  Crosshair as AimOutlined,
  MapPin as EnvironmentOutlined,
  Undo2 as RollbackOutlined,
} from 'lucide-vue-next';
import type { EChartsOption } from 'echarts';
import { computed, onMounted, ref, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';

import {
  fetchCurrentScenario,
  fetchMetrics,
  fetchPlots,
  fetchPlotSeries,
  fetchPlotSummary,
  getApiErrorMessage,
} from '@/api';
import { fetchFarmEvents, fetchGrowthStages, fetchReminders } from '@/api/twin';
import {
  DataTable,
  EChartView,
  EmptyState,
  ErrorState,
  PageContainer,
  ReminderCard,
  ReportExportButton,
  ReportHeader,
  SelectControl,
  StatusTag,
} from '@/components/base';
import { buildWaterManagementOption } from '@/services/overviewCharts';
import { buildGrowthProgressOption } from '@/services/plotProfileCharts';
import {
  deviceLabel,
  remindersActiveOn,
  snapshotChange,
  snapshotGroup,
  worstReminderLevel,
  type SnapshotChange,
  type SnapshotGroup,
} from '@/services/plotProfileView';
import { buildExportFileName } from '@/services/reportExport';
import { usePlaybackStore } from '@/stores/playback';
import { reminderCategoryLabel, reminderMeta, type ReminderCategoryCode } from '@/utils/status';
import { Button } from '@/components/ui/button';
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group';
import {
  buildMapTwinLocation,
  buildPlotDetailRequestPlan,
  shouldReloadPlotDetail,
} from '@/services/pageLinkage';
import type { TableColumnsType } from '@/types/table';
import type {
  FarmEvent,
  GrowthStagesResponse,
  Metric,
  MetricSeries,
  Plot,
  PlotSeriesResponse,
  PlotSummaryResponse,
  Reminder,
  TwinScenario,
} from '@/types/api';

interface MetricSnap {
  metric_code: string;
  metric_name: string;
  value: number | string | null;
  unit: string;
  quality_flag: string;
  group: SnapshotGroup;
  observedAt: string;
  change: SnapshotChange;
}

const SNAPSHOT_GROUPS: Array<{ key: SnapshotGroup; label: string; note: string }> = [
  { key: 'monitor', label: '田间监测', note: '每小时，日聚合' },
  { key: 'survey', label: '长势与调查', note: '每日或每 5 天' },
  { key: 'lab', label: '土壤化验', note: '每季一次' },
];

const route = useRoute();
const router = useRouter();
const loading = ref(false);
const error = ref('');
const plotNotFound = ref(false);
const selectedPlotId = ref(String(route.params.plotId ?? ''));
const plots = ref<Plot[]>([]);
const metrics = ref<Metric[]>([]);
const summary = ref<PlotSummaryResponse>();
const series = ref<PlotSeriesResponse>();
const playback = usePlaybackStore();
const asOfDate = computed(() => playback.currentDate);
const growth = ref<GrowthStagesResponse>();
const scenario = ref<TwinScenario>();
const plotReminders = ref<Reminder[]>([]);
const plotEvents = ref<FarmEvent[]>([]);
const selectedTrendMetric = ref<string | undefined>('');
const trendRange = ref<string>('30');
const trendRangeOptions = [
  { label: '近7天', value: '7' },
  { label: '近15天', value: '15' },
  { label: '近30天', value: '30' },
  { label: '全部', value: 'all' },
];

const metricDisplayNames: Record<string, string> = {
  water_temperature: '水温',
  soil_temperature: '土温',
  soil_moisture: '土壤含水率',
  accumulated_temperature: '有效积温',
  soluble_total_salt: '盐分',
  leaf_area_index: 'LAI',
};

const requiredMetricOrder = [
  'water_level',
  'water_temperature',
  'soil_temperature',
  'air_temperature',
  'air_humidity',
  'rainfall',
  'crop_growth',
  'accumulated_temperature',
  'soil_moisture',
  'plant_height',
  'leaf_area_index',
  'chlorophyll',
  'nitrogen',
  'phosphorus',
  'potassium',
  'ph',
  'organic_matter',
  'soluble_total_salt',
];

const pageTitle = computed(() => `地块画像 / ${summary.value?.plot.plot_code ?? selectedPlotCode.value ?? '--'}`);
const selectedPlotCode = computed(() => plots.value.find((plot) => plot.plot_id === selectedPlotId.value)?.plot_code);
const mapTwinLocation = computed(() => buildMapTwinLocation(selectedPlotId.value));

const plotArea = computed(() => {
  const plot = summary.value?.plot;
  const area = plot?.area_mu ?? (plot ? calculatePolygonAreaMu(plot) : undefined);
  return area ? `约 ${area.toFixed(1)} 亩` : '--';
});

// 品种与插秧日期来自 API；预计抽穗 / 成熟日期等生育期信息在 WP8 接入生育期接口后展示。
const riceVariety = computed(() => summary.value?.plot.variety_name || '--');
const transplantDate = computed(() => summary.value?.plot.transplant_date || '--');

const latestObservation = computed(() =>
  [...(summary.value?.latest_observations ?? [])].sort((a, b) => b.observed_at.localeCompare(a.observed_at))[0],
);
const latestDate = computed(() => latestObservation.value?.observed_at ?? '--');

/** 身份栏只放地块本身的信息；批次与来源见下方"观测批次记录"。 */
const summaryFacts = computed(() => [
  { label: '地块面积', value: plotArea.value },
  { label: '水稻品种', value: riceVariety.value },
  { label: '插秧日期', value: transplantDate.value },
  { label: '当前生育期', value: summary.value?.current_stage_name ?? '--' },
  { label: '监测设备', value: (summary.value?.plot.device_ids ?? []).map(deviceLabel).join('、') || '--' },
  { label: '数据截至', value: asOfDate.value || latestDate.value },
]);

/** 地块总体状态看"当天仍在触发的提醒"，不看读数质量（读数质量正常不等于田块没问题）。 */
const dayReminders = computed(() => remindersActiveOn(plotReminders.value, asOfDate.value || latestDate.value));
const dayReminderLevel = computed(() => worstReminderLevel(dayReminders.value));
const dayReminderMeta = computed(() => reminderMeta(dayReminderLevel.value));

const metricSnapshots = computed<MetricSnap[]>(() => {
  const observations = summary.value?.latest_observations ?? [];
  const seriesData = series.value?.series ?? [];
  const metricMap = new Map(metrics.value.map((metric) => [metric.metric_code, metric]));
  const orderedMetricCodes = [
    ...requiredMetricOrder.filter((metricCode) => metricMap.has(metricCode)),
    ...metrics.value
      .map((metric) => metric.metric_code)
      .filter((metricCode) => !requiredMetricOrder.includes(metricCode)),
  ];

  return orderedMetricCodes.map((metricCode) => {
    const metricDef = metricMap.get(metricCode);
    const obs = observations.find((item) => item.metric_code === metricCode);
    const metricSeries = seriesData.find((s) => s.metric_code === metricCode);
    const points = [...(metricSeries?.points ?? [])].sort((a, b) => a.observed_at.localeCompare(b.observed_at));
    const currentObservedAt = obs?.observed_at ?? points[points.length - 1]?.observed_at;
    const lastIdx = currentObservedAt ? points.findIndex((p) => p.observed_at === currentObservedAt) : -1;
    const prevPoint = lastIdx > 0 ? points[lastIdx - 1] : undefined;
    const unit = obs?.unit ?? metricDef?.unit ?? '';
    const digits = metricCode === 'ph' || metricCode === 'crop_growth' ? 2 : 1;

    return {
      metric_code: metricCode,
      metric_name: metricDisplayNames[metricCode] ?? obs?.metric_name ?? metricDef?.metric_name ?? metricCode,
      value: obs?.value ?? null,
      unit,
      quality_flag: obs?.quality_flag ?? 'empty',
      group: snapshotGroup(metricDef?.frequency),
      observedAt: currentObservedAt ? currentObservedAt.slice(5) : '--',
      // 单位已在数值旁显示，差值里不再重复，避免窄卡片折行。
      change: snapshotChange(toNumber(obs?.value ?? null), toNumber(prevPoint?.value ?? null), '', digits),
    };
  });
});

const snapshotGroups = computed(() =>
  SNAPSHOT_GROUPS
    .map((group) => ({ ...group, items: metricSnapshots.value.filter((item) => item.group === group.key) }))
    .filter((group) => group.items.length),
);

/** 右侧"其他指标"可选项：水位已有主图，不再重复。 */
const trendMetricOptions = computed(() =>
  metricSnapshots.value
    .filter((item) => item.metric_code !== 'water_level')
    .map((item) => ({
      label: `${item.metric_name}${item.unit ? ` (${item.unit})` : ''}`,
      value: item.metric_code,
    })),
);

const activeSeries = computed<MetricSeries | undefined>(() =>
  series.value?.series.find((s) => s.metric_code === selectedTrendMetric.value),
);
const waterSeries = computed<MetricSeries | undefined>(() =>
  series.value?.series.find((s) => s.metric_code === 'water_level'),
);

/** 截至回放日期（未回放时截至最新观测）并按时间范围截取，与驾驶舱、地图页口径一致。 */
function pointsInRange(target: MetricSeries | undefined) {
  const sorted = [...(target?.points ?? [])].sort((a, b) => a.observed_at.localeCompare(b.observed_at));
  const points = asOfDate.value ? sorted.filter((p) => p.observed_at <= asOfDate.value) : sorted;
  if (trendRange.value === 'all') return points;
  const days = parseInt(trendRange.value, 10);
  if (!days || points.length === 0) return points;
  const latestPointDate = points[points.length - 1].observed_at;
  const cutoff = new Date(`${latestPointDate}T00:00:00Z`);
  cutoff.setUTCDate(cutoff.getUTCDate() - days + 1);
  const cutoffStr = cutoff.toISOString().slice(0, 10);
  return points.filter((p) => p.observed_at >= cutoffStr);
}

const trendPoints = computed(() => pointsInRange(activeSeries.value));
const waterPoints = computed(() => pointsInRange(waterSeries.value));
const waterOption = computed<EChartsOption>(() =>
  buildWaterManagementOption(
    waterSeries.value ? { ...waterSeries.value, points: waterPoints.value } : undefined,
    plotEvents.value,
    asOfDate.value,
  ),
);

const growthOption = computed(() => buildGrowthProgressOption(growth.value, asOfDate.value));
const reportFileName = computed(() =>
  buildExportFileName(['地块画像', summary.value?.plot.plot_code, asOfDate.value || latestDate.value]),
);
const selectedTrendLabel = computed(
  () => trendMetricOptions.value.find((option) => option.value === selectedTrendMetric.value)?.label ?? '',
);
const trendSaveName = computed(() => {
  const metricName = metricSnapshots.value.find((item) => item.metric_code === selectedTrendMetric.value)?.metric_name;
  return `${summary.value?.plot.plot_code ?? ''}_${metricName ?? '趋势'}_${asOfDate.value || latestDate.value}`;
});

const keyEvents = computed(() =>
  plotEvents.value.filter((event) => !['irrigation', 'drainage'].includes(event.event_type)),
);
const routineCounts = computed(() => ({
  irrigation: plotEvents.value.filter((event) => event.event_type === 'irrigation').length,
  drainage: plotEvents.value.filter((event) => event.event_type === 'drainage').length,
}));

const trendLineOption = computed<EChartsOption>(() => {
  const metric = activeSeries.value;
  const metricDef = metrics.value.find((m) => m.metric_code === selectedTrendMetric.value);
  const normalRange = metricDef?.normal_range;

  const markArea = (normalRange?.min != null && normalRange?.max != null)
    ? { data: [[{ yAxis: normalRange.min }, { yAxis: normalRange.max }] as [{ yAxis: number }, { yAxis: number }]], itemStyle: { color: 'rgba(22, 163, 106, 0.06)' }, silent: true }
    : undefined;

  return {
    tooltip: { trigger: 'axis', backgroundColor: '#fff', borderColor: '#edf2ef', textStyle: { color: '#1f2937' } },
    grid: { top: 32, right: 24, bottom: 36, left: 48 },
    xAxis: {
      type: 'category',
      data: trendPoints.value.map((p) => p.observed_at),
      boundaryGap: false,
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: { color: '#6b7280' },
    },
    yAxis: {
      type: 'value',
      name: metric?.unit ?? '',
      nameTextStyle: { color: '#9ca3af' },
      axisLine: { show: false },
      axisTick: { show: false },
      splitLine: { lineStyle: { color: '#edf2ef' } },
      axisLabel: { color: '#9ca3af' },
    },
    series: [{
      name: metric?.metric_name ?? '指标',
      type: 'line',
      smooth: true,
      symbolSize: 6,
      lineStyle: { width: 2.5, color: '#15905d' },
      itemStyle: { color: '#15905d' },
      areaStyle: { color: 'rgba(21, 144, 93, 0.10)' },
      data: trendPoints.value.map((p) => toNumber(p.value)),
      markArea,
    }],
  };
});

const reminderCountsByCategory = computed(() => {
  const counts: Record<string, number> = {};
  plotReminders.value.forEach((item) => { counts[item.category] = (counts[item.category] ?? 0) + 1; });
  return counts;
});

const batchRows = computed(() => {
  const points = (series.value?.series ?? [])
    .flatMap((item) => item.points)
    .filter((point) => !asOfDate.value || point.observed_at <= asOfDate.value);
  const batchMap = new Map<string, {
    batch_id: string;
    observed_at: string;
    data_source_id: string;
    metric_count: number;
    quality_flag: string;
    remark: string;
  }>();
  for (const point of points) {
    const key = `${point.batch_id}-${point.observed_at}`;
    const existing = batchMap.get(key);
    if (existing) {
      existing.metric_count++;
      existing.quality_flag = mergeQualityFlag(existing.quality_flag, point.quality_flag);
    } else {
      batchMap.set(key, {
        batch_id: point.batch_id,
        observed_at: point.observed_at,
        data_source_id: point.data_source_id,
        metric_count: 1,
        quality_flag: point.quality_flag,
        remark: point.quality_flag === 'normal' ? '--' : qualityRemark(point.quality_flag),
      });
    }
  }
  return [...batchMap.values()]
    .sort((a, b) => b.observed_at.localeCompare(a.observed_at))
    .slice(0, 8)
    .map((item) => ({
      ...item,
      remark: item.quality_flag === 'normal' ? '--' : qualityRemark(item.quality_flag),
      id: `${item.batch_id}-${item.observed_at}`,
    }));
});

const batchColumns: TableColumnsType = [
  { title: '批次编号', dataIndex: 'batch_id', key: 'batch_id', ellipsis: true },
  { title: '观测日期', dataIndex: 'observed_at', key: 'observed_at', width: 110 },
  { title: '数据来源', dataIndex: 'data_source_id', key: 'data_source_id', ellipsis: true },
  { title: '观测指标数', dataIndex: 'metric_count', key: 'metric_count', width: 100 },
  { title: '数据质量', dataIndex: 'quality_flag', key: 'quality_flag', width: 90 },
  { title: '备注', dataIndex: 'remark', key: 'remark', ellipsis: true },
];

onMounted(async () => {
  await initialize();
});

watch(
  () => route.params.plotId,
  async (plotId) => {
    if (shouldReloadPlotDetail(selectedPlotId.value, plotId)) {
      selectedPlotId.value = Array.isArray(plotId) ? plotId[0] : String(plotId);
      await loadPlot();
    }
  },
);

async function initialize() {
  loading.value = true;
  error.value = '';
  try {
    const [plotData, metricData, scenarioData] = await Promise.all([
      fetchPlots(),
      fetchMetrics(),
      // 场景信息只用于报告页眉，失败不影响画像。
      fetchCurrentScenario().catch(() => undefined),
    ]);
    plots.value = plotData.items;
    metrics.value = metricData.items;
    scenario.value = scenarioData;
    selectedPlotId.value = selectedPlotId.value || plotData.items[0]?.plot_id || '';
    await loadPlot();
  } catch (currentError) {
    error.value = getApiErrorMessage(currentError, '地块画像基础数据加载失败。');
  } finally {
    loading.value = false;
  }
}

async function loadPlot() {
  const requestPlan = buildPlotDetailRequestPlan(selectedPlotId.value);
  if (!requestPlan) return;
  loading.value = true;
  error.value = '';
  plotNotFound.value = false;
  try {
    const [summaryData, seriesData, growthData, reminderData, eventData] = await Promise.all([
      fetchPlotSummary(requestPlan.summaryPlotId, asOfDate.value || undefined),
      fetchPlotSeries(requestPlan.seriesFilters),
      fetchGrowthStages(requestPlan.summaryPlotId),
      fetchReminders({ plotId: requestPlan.summaryPlotId, endDate: asOfDate.value || undefined }),
      fetchFarmEvents({ plotId: requestPlan.summaryPlotId, endDate: asOfDate.value || undefined }),
    ]);
    summary.value = summaryData;
    series.value = seriesData;
    growth.value = growthData;
    plotReminders.value = reminderData.items;
    plotEvents.value = eventData.items;
    const nextMetric = seriesData.series.find((item) => item.metric_code === 'air_temperature')
      ?? seriesData.series.find((item) => item.metric_code !== 'water_level');
    if (!selectedTrendMetric.value && nextMetric) {
      selectedTrendMetric.value = nextMetric.metric_code;
    }
  } catch (currentError) {
    summary.value = undefined;
    series.value = undefined;
    const message = getApiErrorMessage(currentError, '地块画像加载失败。');
    error.value = message;
    plotNotFound.value = message.includes('未找到地块');
  } finally {
    loading.value = false;
  }
}

function formatValue(value: number | string | null): string {
  if (value === null || value === undefined || value === '') return '--';
  if (typeof value === 'number') return value.toLocaleString('zh-CN', { maximumFractionDigits: 2 });
  return value;
}

function formatMetricValue(value: number | string | null): string {
  if (value === null || value === undefined || value === '') return '暂无数据';
  return formatValue(value);
}

function toNumber(value: number | string | null): number | null {
  if (typeof value === 'number' && Number.isFinite(value)) return value;
  if (typeof value === 'string' && value.trim()) {
    const n = Number(value);
    return Number.isFinite(n) ? n : null;
  }
  return null;
}

const SOURCE_LABELS: Array<[string, string]> = [
  ['field-node', '模拟田间节点'],
  ['weather', '模拟气象站'],
  ['survey', '模拟田间调查'],
  ['lab', '模拟土壤化验'],
  ['derived', '派生计算'],
];

function sourceLabel(value?: string | null) {
  if (!value) return '--';
  const matched = SOURCE_LABELS.find(([key]) => value.includes(key));
  if (matched) return matched[1];
  if (value.includes('mock') || value.includes('simulated') || value.includes('demo')) return '模拟数据';
  return value;
}

function mergeQualityFlag(current: string, next: string) {
  const order: Record<string, number> = { normal: 0, missing: 1, drift: 2, outlier: 3, error: 4 };
  return (order[next] ?? 0) > (order[current] ?? 0) ? next : current;
}

function qualityRemark(flag: string) {
  if (flag === 'missing') return '存在缺失指标';
  if (flag === 'drift') return '存在疑似漂移指标';
  if (flag === 'outlier' || flag === 'abnormal') return '存在异常指标';
  if (flag === 'error' || flag === 'critical') return '存在严重质量问题';
  return '--';
}

function returnToMap() {
  void router.push('/map-twin');
}

function handleTrendRangeUpdate(value: unknown) {
  const nextValue = Array.isArray(value) ? value[0] : value;
  if (typeof nextValue === 'string' && nextValue) {
    trendRange.value = nextValue;
  }
}

function calculatePolygonAreaMu(plot: Plot) {
  if (plot.geometry?.type !== 'Polygon' || !Array.isArray(plot.geometry.coordinates)) {
    return undefined;
  }
  const ring = plot.geometry.coordinates[0];
  if (!Array.isArray(ring) || ring.length < 4) {
    return undefined;
  }

  const points = ring
    .filter((point): point is [number, number] =>
      Array.isArray(point) && typeof point[0] === 'number' && typeof point[1] === 'number',
    );
  if (points.length < 4) {
    return undefined;
  }

  const avgLat = points.reduce((sum, [, lat]) => sum + lat, 0) / points.length;
  const metersPerDegreeLat = 111_320;
  const metersPerDegreeLng = 111_320 * Math.cos((avgLat * Math.PI) / 180);
  const projected = points.map(([lng, lat]) => [lng * metersPerDegreeLng, lat * metersPerDegreeLat]);
  let area = 0;
  for (let index = 0; index < projected.length; index += 1) {
    const [x1, y1] = projected[index];
    const [x2, y2] = projected[(index + 1) % projected.length];
    area += x1 * y2 - x2 * y1;
  }
  return Math.abs(area) / 2 / 666.667;
}
</script>

<style scoped>
.plot-empty {
  display: grid;
  justify-items: center;
  gap: 16px;
  padding: 36px 24px;
}

.plot-summary {
  display: grid;
  grid-template-columns: minmax(220px, 0.72fr) minmax(0, 2fr) auto;
  align-items: center;
  gap: 20px;
  padding: 22px 24px;
}

.plot-summary__identity {
  min-width: 0;
}

.plot-summary__id {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 6px;
}

.plot-summary__id strong {
  font-size: 28px;
  font-weight: 600;
  color: var(--rf-primary);
}

.plot-summary h2 {
  margin: 0 0 8px;
  color: var(--rf-text);
  font-size: 18px;
  font-weight: 700;
}

.plot-summary__region {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: var(--rf-text-muted);
  font-size: 13px;
}

.plot-summary__region :deep(svg) {
  color: var(--rf-text-soft);
}

.plot-summary__facts {
  display: grid;
  grid-template-columns: repeat(6, minmax(96px, 1fr));
  min-width: 0;
}

.plot-summary__fact {
  min-width: 0;
  border-left: 1px solid var(--rf-border-soft);
  padding: 4px 14px;
}

.plot-summary__fact span {
  display: block;
  color: var(--rf-text-muted);
  font-size: 12px;
  line-height: 1.4;
}

.plot-summary__fact strong {
  display: -webkit-box;
  margin-top: 8px;
  color: var(--rf-text);
  font-size: 15px;
  font-weight: 600;
  line-height: 1.25;
  overflow: hidden;
  overflow-wrap: anywhere;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
}

.plot-summary__actions {
  justify-self: end;
}

.plot-summary__alert {
  padding: 2px 8px;
  border: 1px solid;
  border-radius: var(--rf-radius-tag);
  font-size: 12px;
  font-weight: 650;
}

.plot-summary__calm {
  color: var(--rf-text-soft);
  font-size: 12px;
}

/* 水分管理为主图（约 2/3 宽），右侧为可切换的其他指标。 */
.plot-water-row {
  display: grid;
  grid-template-columns: minmax(0, 2fr) minmax(300px, 1fr);
  gap: 16px;
}

.plot-water {
  min-width: 0;
  padding: 18px 16px 12px;
}

.plot-water .plot-trend__header {
  align-items: flex-start;
}

.plot-water .plot-trend__range {
  flex-shrink: 0;
  margin-bottom: 0;
}

.plot-water .plot-trend__range :deep(button) {
  white-space: nowrap;
}

.plot-metrics {
  min-width: 0;
  padding: 18px 20px;
}

.plot-metrics__header {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  justify-content: space-between;
  gap: 4px 12px;
  margin-bottom: 12px;
}

.metric-groups {
  display: grid;
  gap: 14px;
}

.metric-group h4 {
  display: flex;
  align-items: baseline;
  gap: 8px;
  margin: 0 0 8px;
  color: var(--rf-text);
  font-size: 13px;
  font-weight: 700;
}

.metric-group h4 small {
  color: var(--rf-text-soft);
  font-size: 12px;
  font-weight: 400;
}

.metric-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
  gap: 8px;
}

/* 指标卡去掉阴影和彩色边，只有读数异常时才加左侧色条。 */
.metric-snap {
  border: 1px solid var(--rf-border-soft);
  border-radius: var(--rf-radius-lg);
  background: var(--rf-surface);
  padding: 10px 12px;
}

.metric-snap--flagged {
  border-left: 3px solid var(--rf-status-warning);
}

.metric-snap header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  min-height: 22px;
  margin-bottom: 4px;
}

.metric-snap__name {
  color: var(--rf-text-muted);
  font-size: 12px;
  font-weight: 600;
}

.metric-snap__value {
  display: flex;
  align-items: baseline;
  gap: 4px;
  margin-bottom: 4px;
}

.metric-snap__value strong {
  color: var(--rf-text);
  font-size: 20px;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  line-height: 1.1;
}

.metric-snap__value small {
  color: var(--rf-text-soft);
  font-size: 12px;
}

.metric-snap__change {
  display: flex;
  justify-content: space-between;
  gap: 6px;
  color: var(--rf-text-soft);
  font-size: 12px;
}
.plot-trend {
  padding: 18px 16px;
}

.plot-trend__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 12px;
}

.plot-trend__select {
  flex: 1;
  min-width: 0;
}

.plot-trend__range {
  margin-bottom: 14px;
}

.plot-bottom-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.35fr) minmax(360px, 0.9fr) minmax(260px, 0.65fr);
  gap: 16px;
  align-items: stretch;
}

.warnings-panel {
  padding: 18px 20px;
}

.warnings-panel__header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 14px;
  margin-bottom: 14px;
}

.warnings-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
  margin: 0 0 16px;
  padding: 0;
  list-style: none;
}

.warnings-list li {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) auto;
  align-items: center;
  gap: 12px;
}

.warnings-list__body {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.warnings-list__body strong {
  color: var(--rf-text);
  font-size: 13px;
  font-weight: 700;
}

.warnings-list__body span {
  color: var(--rf-text-muted);
  font-size: 12px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.warnings-list li small {
  color: var(--rf-text-soft);
  font-size: 11px;
  white-space: nowrap;
}

.plot-growth {
  display: grid;
  gap: 8px;
  padding: 16px 18px;
}

.plot-growth__header {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

.plot-growth__facts {
  display: flex;
  gap: 20px;
  margin: 0;
}

.plot-growth__facts div {
  display: grid;
  gap: 2px;
}

.plot-growth__facts dt {
  color: var(--rf-text-muted);
  font-size: 12px;
}

.plot-growth__facts dd {
  margin: 0;
  font-size: 15px;
  font-weight: 650;
  font-variant-numeric: tabular-nums;
}

.plot-history__summary {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 10px;
  margin: 0 0 8px;
  color: var(--rf-text-muted);
  font-size: 12px;
}

.plot-history__list {
  display: grid;
  gap: 6px;
  max-height: 340px;
  overflow: auto;
}

.plot-history__note {
  margin: 8px 0 0;
  color: var(--rf-text-soft);
  font-size: 11px;
}

.plot-events {
  display: grid;
  gap: 8px;
  max-height: 340px;
  margin: 0;
  padding: 0;
  overflow: auto;
  list-style: none;
}

.plot-events li {
  display: grid;
  grid-template-columns: 44px 1fr;
  gap: 8px;
  padding-bottom: 8px;
  border-bottom: 1px solid var(--rf-border-soft);
}

.plot-events time {
  color: var(--rf-primary);
  font-size: 12px;
  font-variant-numeric: tabular-nums;
  font-weight: 650;
}

.plot-events strong {
  display: block;
  font-size: 13px;
}

.plot-events span {
  color: var(--rf-text-muted);
  font-size: 12px;
}

.suggestions {
  border-top: 1px solid var(--rf-border-soft);
  padding-top: 14px;
}

.suggestions h4 {
  margin: 0 0 8px;
  color: var(--rf-text);
  font-size: 13px;
  font-weight: 700;
}

.suggestions ul {
  margin: 0;
  padding: 0 0 0 18px;
  color: var(--rf-text-muted);
  font-size: 12px;
  line-height: 1.8;
}

.plot-note-panel {
  display: flex;
  min-height: 260px;
  flex-direction: column;
  padding: 18px 20px;
}

.plot-note-panel__empty {
  display: grid;
  flex: 1;
  place-items: center;
  align-content: center;
  gap: 8px;
  border: 1px solid var(--rf-border-soft);
  border-radius: var(--rf-radius);
  background: var(--rf-surface-soft);
  color: var(--rf-text-muted);
  text-align: center;
}

.plot-note-panel__empty span {
  font-size: 13px;
  font-weight: 700;
}

.plot-note-panel__empty small {
  max-width: 220px;
  color: var(--rf-text-soft);
  font-size: 12px;
  line-height: 1.6;
}

@media (max-width: 1180px) {
  .plot-summary,
  .plot-water-row {
    grid-template-columns: 1fr;
  }

  .plot-summary__facts {
    grid-template-columns: repeat(3, minmax(0, 1fr));
    row-gap: 12px;
  }

  .plot-summary__fact {
    border-left: 0;
    border-top: 1px solid var(--rf-border-soft);
    padding: 12px 0 0;
  }

  .plot-summary__actions {
    justify-self: start;
  }
}

@media (max-width: 1380px) {
  .plot-bottom-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 920px) {
  .plot-summary__facts {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .metric-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

/* 打印版式（A4 横向）：身份栏 → 生育进度 → 水位主图 + 其他指标 → 指标快照 → 提醒、农事、批次。 */
html.rf-print .plot-summary {
  grid-template-columns: auto minmax(0, 1fr);
}

html.rf-print .plot-summary__facts {
  grid-template-columns: repeat(6, minmax(0, 1fr));
}

html.rf-print .plot-summary__fact {
  border-top: 0;
  border-left: 1px solid var(--rf-border-soft);
  padding: 0 10px;
}

html.rf-print .plot-water-row {
  grid-template-columns: minmax(0, 2fr) minmax(0, 1fr);
  gap: 10px;
  break-inside: avoid;
}

html.rf-print .plot-water-row :deep(.echart-view) {
  height: 230px !important;
}

html.rf-print .plot-trend__header h3 {
  white-space: nowrap;
}

/* 指标快照在打印时压缩为 6 列。 */
html.rf-print .metric-grid {
  grid-template-columns: repeat(6, minmax(0, 1fr));
  gap: 6px;
}

html.rf-print .metric-snap {
  padding: 6px 8px;
}

html.rf-print .metric-snap__value strong {
  font-size: 16px;
}

html.rf-print .plot-history__list,
html.rf-print .plot-events {
  max-height: none;
  overflow: visible;
}

html.rf-print .plot-bottom-grid {
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  gap: 10px;
}

html.rf-print .plot-bottom-grid > :first-child {
  grid-column: 1 / -1;
  order: 2;
  break-inside: avoid;
}

html.rf-print .plot-growth,
html.rf-print .plot-metrics,
html.rf-print .warnings-panel,
html.rf-print .plot-note-panel {
  break-inside: avoid;
}</style>
