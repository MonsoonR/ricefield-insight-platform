<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue';
import { useRouter } from 'vue-router';

import { fetchCurrentScenario, fetchDates, fetchMetricCompare, fetchMetrics, getApiErrorMessage } from '@/api';
import { fetchTrendCompare } from '@/api/twin';
import { ChartCard, EChartView, ErrorState, PageContainer, SelectControl, StatusTag } from '@/components/base';
import {
  buildRankingOption,
  buildTrendCompareOption,
  mostOffTarget,
  regionStats,
  targetDeviations,
  withDeviation,
  type RankingMode,
} from '@/services/compareView';
import { buildMapTwinLocation } from '@/services/pageLinkage';
import { windowAround } from '@/services/playback';
import { aggregationLabel, frequencyLabel } from '@/utils/labels';
import { usePlaybackStore } from '@/stores/playback';
import type { Metric, MetricCompareResponse, RegionCode, TrendCompareResponse } from '@/types/api';

const router = useRouter();
const playback = usePlaybackStore();

const metrics = ref<Metric[]>([]);
const metricCode = ref('water_level');
const region = ref<RegionCode>('all');
const range = ref('30');
/** 有目标区间的指标（田面水位）默认按"偏离目标"排行，其余指标默认按数值。 */
const rankingMode = ref<RankingMode>('target');
const tableOpen = ref(false);
/** 用户点过某块田后不再自动改高亮。 */
let userHighlighted = false;
const granularity = ref<'day' | 'hour'>('day');
const compare = ref<MetricCompareResponse>();
const trend = ref<TrendCompareResponse>();
const highlightPlotId = ref<string>();
const loading = ref(false);
const error = ref('');
let requestSeq = 0;

const PRIORITY_LABEL: Record<string, string> = { core: '核心', auxiliary: '辅助', derived: '派生', secondary: '化验' };
const metricOptions = computed(() =>
  metrics.value.map((metric) => ({
    label: `${metric.metric_name}（${PRIORITY_LABEL[metric.priority ?? ''] ?? '指标'}）`,
    value: metric.metric_code,
  })),
);
const regionOptions = [
  { label: '全部区域', value: 'all' },
  { label: '试验一区', value: 'east' },
  { label: '试验二区', value: 'west' },
];
const rangeOptions = [
  { label: '前后各一周', value: '14' },
  { label: '近 30 天', value: '30' },
  { label: '全季', value: 'season' },
];
const currentMetric = computed(() => metrics.value.find((metric) => metric.metric_code === metricCode.value));
const unit = computed(() => currentMetric.value?.unit ?? '');
const rows = computed(() => withDeviation(compare.value?.items ?? []));
const stats = computed(() => regionStats(compare.value?.items ?? []));
const trendOption = computed(() => buildTrendCompareOption(trend.value, highlightPlotId.value, compare.value?.observed_at));
const targets = computed(() => targetDeviations(rows.value, trend.value, compare.value?.observed_at));
const hasTargets = computed(() => targets.value.size > 0);
const effectiveRanking = computed<RankingMode>(() =>
  rankingMode.value === 'target' && !hasTargets.value ? 'value' : rankingMode.value);
const rankingOption = computed(() =>
  buildRankingOption(rows.value, effectiveRanking.value, compare.value?.scale_hint, unit.value, targets.value));
const rankingDescription = computed(() => ({
  target: '偏离当日目标区间多少：土黄为偏低、蓝为偏高、绿为在目标内',
  value: '纵轴按数据范围缩放，便于看出差异',
  deviation: '各地块与当日均值的差',
}[effectiveRanking.value]));
const offTargetCount = computed(() => [...targets.value.values()].filter((item) => item.deviation !== 0).length);
const lowFrequency = computed(() => ['5d', 'season'].includes(currentMetric.value?.frequency ?? ''));
const hourlyAvailable = computed(() => currentMetric.value?.frequency === '1h');
const effectiveGranularity = computed(() => (hourlyAvailable.value ? granularity.value : 'day'));

onMounted(initialize);

watch(() => [metricCode.value, region.value, range.value, effectiveGranularity.value, playback.currentDate], () => {
  if (metrics.value.length) void load();
});

async function initialize() {
  try {
    const [metricData, dateData, scenario] = await Promise.all([fetchMetrics(), fetchDates(), fetchCurrentScenario()]);
    metrics.value = metricData.items;
    if (!playback.seasonStart && dateData.items.length) {
      playback.initSeason({
        start: dateData.items[0],
        end: dateData.items[dateData.items.length - 1],
        defaultDate: scenario.default_date ?? dateData.items[dateData.items.length - 1],
      });
    }
    await load();
  } catch (currentError) {
    error.value = getApiErrorMessage(currentError, '指标对比基础数据加载失败。');
  }
}

async function load() {
  const seq = ++requestSeq;
  const date = playback.currentDate;
  loading.value = true;
  error.value = '';
  try {
    const compareData = await fetchMetricCompare({ region: region.value, metricCode: metricCode.value, observedAt: date });
    const window = range.value === 'season'
      ? { startDate: playback.seasonStart, endDate: playback.seasonEnd }
      : windowAround(date, Number(range.value) - (range.value === '14' ? 7 : 1), range.value === '14' ? 7 : 0, playback.seasonStart, playback.seasonEnd);
    const trendData = await fetchTrendCompare({
      metricCode: metricCode.value,
      startDate: window.startDate,
      endDate: window.endDate,
      plotIds: compareData.items.map((item) => item.plot_id),
      granularity: effectiveGranularity.value,
    });
    if (seq !== requestSeq) return;
    compare.value = compareData;
    trend.value = trendData;
    // 默认高亮偏离目标最大的地块，8 条线里先看到"最该关注"的那块田（U18）。
    if (!userHighlighted) highlightPlotId.value = mostOffTarget(targets.value);
  } catch (currentError) {
    if (seq === requestSeq) error.value = getApiErrorMessage(currentError, '指标对比数据加载失败。');
  } finally {
    if (seq === requestSeq) loading.value = false;
  }
}

/** 小数位按指标字典的 precision 固定（7.30 / 9.28 不再一个一位一个两位）。 */
function formatNumber(value: number | null | undefined, digits = currentMetric.value?.precision ?? 1) {
  return value === null || value === undefined ? '--' : value.toFixed(digits);
}

function toggleHighlight(plotId: string) {
  userHighlighted = true;
  highlightPlotId.value = highlightPlotId.value === plotId ? undefined : plotId;
}

/** 点击排行柱高亮对应地块的曲线。 */
function onRankingClick(params: unknown) {
  const code = (params as { name?: string }).name;
  const row = rows.value.find((item) => item.plot_code === code);
  if (row) toggleHighlight(row.plot_id);
}

function targetText(plotId: string) {
  const target = targets.value.get(plotId);
  if (!target) return '--';
  if (target.deviation === 0) return '在目标内';
  return target.deviation < 0 ? `偏低 ${Math.abs(target.deviation)}` : `偏高 ${target.deviation}`;
}
</script>

<template>
  <PageContainer>
    <section class="compare-filters panel">
      <label><span>指标</span><SelectControl v-model="metricCode" :options="metricOptions" :allow-empty="false" /></label>
      <label><span>区域</span><SelectControl v-model="region" :options="regionOptions" :allow-empty="false" /></label>
      <label><span>趋势范围</span><SelectControl v-model="range" :options="rangeOptions" :allow-empty="false" /></label>
      <div class="compare-filters__granularity">
        <span>趋势粒度</span>
        <div class="compare-toggle" role="group" aria-label="趋势粒度">
          <button type="button" :class="{ 'is-active': effectiveGranularity === 'day' }" @click="granularity = 'day'">按日</button>
          <button
            type="button"
            :class="{ 'is-active': effectiveGranularity === 'hour' }"
            :disabled="!hourlyAvailable"
            :title="hourlyAvailable ? '显示原始小时读数' : '该指标不是小时频率'"
            @click="granularity = 'hour'"
          >按小时</button>
        </div>
      </div>
      <p class="compare-filters__hint">
        日期在顶栏切换（全站共用）；排行与区域对比用当日聚合值。<template v-if="lowFrequency">该指标为低频调查 / 化验，只在观测日有值。</template>
        <template v-else-if="effectiveGranularity === 'hour'">趋势为原始小时读数，阴影为当前日期。</template>
        <template v-else>小时指标取日均，降水取日合计。</template>
      </p>
    </section>

    <ErrorState v-if="error" :message="error" compact />

    <div class="compare-grid">
      <ChartCard
        class="compare-grid__trend"
        :title="`多地块趋势 · ${currentMetric?.metric_name ?? ''}`"
        :description="`${highlightPlotId ? `已高亮 ${rows.find((row) => row.plot_id === highlightPlotId)?.plot_code ?? ''}（${userHighlighted ? '手动选择' : '偏离目标最大'}），` : ''}点击排行柱或明细行可切换高亮；${effectiveGranularity === 'hour' ? '阴影' : '竖线'}为当前日期。`"
        :loading="loading && !trend"
        :empty="!trend?.items.length"
        empty-text="暂无趋势数据"
      >
        <EChartView :option="trendOption" :height="300" />
      </ChartCard>

      <section class="compare-regions panel">
        <h3 class="section-title">区域对比 · {{ compare?.observed_at ?? '--' }}</h3>
        <article v-for="item in stats" :key="item.region" class="compare-region">
          <header>
            <strong>{{ item.region }}</strong>
            <span>{{ item.count }} 块</span>
          </header>
          <p class="compare-region__mean">{{ formatNumber(item.mean) }} <small>{{ unit }}</small></p>
          <dl>
            <div><dt>最高</dt><dd>{{ item.max ? `${formatNumber(item.max.value)}（${item.max.plot}）` : '--' }}</dd></div>
            <div><dt>最低</dt><dd>{{ item.min ? `${formatNumber(item.min.value)}（${item.min.plot}）` : '--' }}</dd></div>
          </dl>
        </article>
        <p class="compare-note">均值只计有值的地块；缺失不按 0 计算。</p>
      </section>

      <ChartCard
        class="compare-grid__rank"
        :title="hasTargets ? `当日排行 · ${offTargetCount} 块偏离目标` : '当日排行'"
        :description="rankingDescription"
        :loading="loading && !compare"
        :empty="!rows.length"
      >
        <template #extra>
          <div class="compare-toggle" role="group" aria-label="排行方式">
            <button v-if="hasTargets" type="button" :class="{ 'is-active': effectiveRanking === 'target' }" @click="rankingMode = 'target'">偏离目标</button>
            <button type="button" :class="{ 'is-active': effectiveRanking === 'value' }" @click="rankingMode = 'value'">数值</button>
            <button type="button" :class="{ 'is-active': effectiveRanking === 'deviation' }" @click="rankingMode = 'deviation'">与均值差</button>
          </div>
        </template>
        <EChartView :option="rankingOption" :height="240" @click="onRankingClick" />
      </ChartCard>

      <section class="compare-metric panel">
        <h3 class="section-title">指标说明</h3>
        <dl v-if="currentMetric">
          <div><dt>名称</dt><dd>{{ currentMetric.metric_name }}（{{ currentMetric.metric_code }}）</dd></div>
          <div><dt>单位 / 频率</dt><dd>{{ currentMetric.unit }} · {{ frequencyLabel(currentMetric.frequency) }}采样 · 按日取{{ aggregationLabel(currentMetric.aggregation) }}</dd></div>
          <div><dt>读数合理范围</dt><dd>{{ currentMetric.normal_range?.min }} ~ {{ currentMetric.normal_range?.max }} {{ currentMetric.unit }}（超出视为读数异常，不代表农艺上合适）</dd></div>
          <div v-if="currentMetric.stage_ranges"><dt>分阶段目标</dt><dd>水位目标随生育期变化，见地块画像水位图目标带</dd></div>
          <div><dt>说明</dt><dd>{{ currentMetric.description }}</dd></div>
        </dl>
      </section>
    </div>

    <!-- 明细与排行图是同一份数据，默认收起（U09）；展开后可跳转画像 / 地图。 -->
    <section class="compare-table panel">
      <button type="button" class="compare-table__toggle" :aria-expanded="tableOpen" @click="tableOpen = !tableOpen">
        <h3 class="section-title">明细（{{ rows.length }} 块）</h3>
        <span>{{ tableOpen ? '收起' : '展开查看数值、与均值差、读数质量，并跳转画像或地图' }}</span>
      </button>
      <div v-if="tableOpen" class="compare-table__scroll">
        <table>
          <thead>
            <tr><th>排名</th><th>地块</th><th>区域</th><th>当日值</th><th v-if="hasTargets">偏离目标</th><th>与均值差</th><th>读数质量</th><th>操作</th></tr>
          </thead>
          <tbody>
            <tr
              v-for="row in rows"
              :key="row.plot_id"
              :class="{ 'is-active': row.plot_id === highlightPlotId }"
              @click="toggleHighlight(row.plot_id)"
            >
              <td>{{ row.rank }}</td>
              <td><strong>{{ row.plot_code }}</strong></td>
              <td>{{ row.region }}</td>
              <td class="num">{{ formatNumber(row.numeric) }} {{ row.numeric !== null ? unit : '' }}</td>
              <td v-if="hasTargets" class="num">{{ targetText(row.plot_id) }}</td>
              <td class="num" :class="{ 'is-low': (row.diff ?? 0) < 0 }">{{ row.diff === null ? '--' : (row.diff > 0 ? `+${row.diff}` : row.diff) }}</td>
              <td><StatusTag :status="row.quality_flag" quiet /></td>
              <td class="compare-table__actions">
                <button type="button" @click.stop="router.push(`/plot-detail/${encodeURIComponent(row.plot_id)}`)">画像</button>
                <button type="button" @click.stop="router.push(buildMapTwinLocation(row.plot_id))">地图</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  </PageContainer>
</template>

<style scoped>
.compare-date {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px;
  border: 1px solid var(--rf-border);
  border-radius: var(--rf-radius);
  background: var(--rf-surface);
}

.compare-date button {
  display: grid;
  width: 28px;
  height: 28px;
  place-items: center;
  border: 0;
  border-radius: 6px;
  background: transparent;
  color: var(--rf-text);
  cursor: pointer;
}

.compare-date strong {
  font-variant-numeric: tabular-nums;
}

.compare-filters {
  display: grid;
  grid-template-columns: repeat(3, minmax(160px, 220px)) auto 1fr;
  align-items: end;
  gap: 12px;
  margin-top: 16px;
  padding: 14px 16px;
}

.compare-filters label {
  display: grid;
  gap: 4px;
  color: var(--rf-text-muted);
  font-size: 12px;
}

.compare-filters__granularity {
  display: grid;
  gap: 4px;
  color: var(--rf-text-muted);
  font-size: 12px;
}

.compare-filters__granularity .compare-toggle button {
  padding: 7px 12px;
}

.compare-toggle button:disabled {
  cursor: not-allowed;
  opacity: 0.45;
}

.compare-filters__hint,
.compare-note {
  margin: 0;
  color: var(--rf-text-soft);
  font-size: 12px;
}

.compare-grid {
  display: grid;
  grid-template-columns: minmax(0, 2fr) minmax(280px, 1fr);
  gap: 16px;
  margin-top: 16px;
}

.compare-regions,
.compare-metric {
  display: grid;
  align-content: start;
  gap: 10px;
  padding: 16px;
}

.compare-region {
  padding: 10px 12px;
  border: 1px solid var(--rf-border-soft);
  border-radius: var(--rf-radius);
}

.compare-region header {
  display: flex;
  justify-content: space-between;
  color: var(--rf-text-muted);
  font-size: 12px;
}

.compare-region header strong {
  color: var(--rf-text);
  font-size: 14px;
}

.compare-region__mean {
  margin: 4px 0;
  color: var(--rf-primary-dark);
  font-size: 24px;
  font-variant-numeric: tabular-nums;
  font-weight: 700;
}

.compare-region__mean small {
  color: var(--rf-text-muted);
  font-size: 12px;
}

.compare-region dl,
.compare-metric dl {
  display: grid;
  gap: 6px;
  margin: 0;
}

.compare-region dl div,
.compare-metric dl div {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  font-size: 13px;
}

.compare-metric dl div {
  display: grid;
  grid-template-columns: 92px 1fr;
}

.compare-region dt,
.compare-metric dt {
  color: var(--rf-text-muted);
}

.compare-region dd,
.compare-metric dd {
  margin: 0;
}

.compare-toggle {
  display: inline-flex;
  overflow: hidden;
  border: 1px solid var(--rf-border);
  border-radius: var(--rf-radius);
}

.compare-toggle button {
  padding: 4px 10px;
  border: 0;
  background: var(--rf-surface);
  color: var(--rf-text-muted);
  cursor: pointer;
  font-size: 12px;
}

.compare-toggle button.is-active {
  background: var(--rf-primary-soft);
  color: var(--rf-primary);
  font-weight: 650;
}

.compare-table {
  margin-top: 16px;
  padding: 16px;
}

.compare-table__scroll {
  margin-top: 10px;
  overflow-x: auto;
}

.compare-table__toggle {
  display: flex;
  width: 100%;
  align-items: baseline;
  gap: 12px;
  padding: 0;
  border: 0;
  background: none;
  cursor: pointer;
  text-align: left;
}

.compare-table__toggle span {
  color: var(--rf-primary);
  font-size: 12px;
}

.compare-table table {
  width: 100%;
  min-width: 640px;
  border-collapse: collapse;
  font-size: 13px;
}

.compare-table th,
.compare-table td {
  padding: 9px 10px;
  border-bottom: 1px solid var(--rf-border-soft);
  text-align: left;
}

.compare-table th {
  color: var(--rf-text-muted);
  font-weight: 600;
}

.compare-table tbody tr {
  cursor: pointer;
}

.compare-table tbody tr:hover,
.compare-table tbody tr.is-active {
  background: var(--rf-primary-soft);
}

.compare-table .num {
  font-variant-numeric: tabular-nums;
}

.compare-table .is-low {
  color: #7a5a12;
}

.compare-table__actions {
  display: flex;
  gap: 6px;
}

.compare-table__actions button {
  padding: 2px 8px;
  border: 1px solid var(--rf-border);
  border-radius: 6px;
  background: var(--rf-surface);
  color: var(--rf-primary);
  cursor: pointer;
  font-size: 12px;
}

@media (max-width: 1100px) {
  .compare-filters,
  .compare-grid {
    grid-template-columns: 1fr;
  }
}
</style>
