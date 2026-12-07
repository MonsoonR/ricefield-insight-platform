<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue';
import { useRouter } from 'vue-router';

import { fetchCurrentScenario, fetchDates, fetchMapLayers, getApiErrorMessage } from '@/api';
import { fetchReminderDetail, fetchReminders } from '@/api/twin';
import { CesiumMapPanel, EChartView, EmptyState, ErrorState, PageContainer, ReminderCard, SelectControl } from '@/components/base';
import type { MapFeatureCollection } from '@/services/mapAnalysis';
import { buildMapTwinLocation } from '@/services/pageLinkage';
import { STAGE_NAMES, buildEvidenceOption, categoryStats, formatDuration, sortReminders } from '@/services/reminderView';
import { usePlaybackStore } from '@/stores/playback';
import type { MapLayersResponse, Reminder, ReminderDetailResponse } from '@/types/api';
import { reminderCategoryLabel, reminderMeta, type ReminderCategoryCode } from '@/utils/status';
import { shortBatchId, sourceLabel } from '@/utils/labels';

const router = useRouter();
const playback = usePlaybackStore();

const scope = ref<'day' | 'season'>('day');
const category = ref('all');
const level = ref('all');
const plotFilter = ref('all');
const reminders = ref<Reminder[]>([]);
const selectedId = ref<string>();
const detail = ref<ReminderDetailResponse>();
const layer = ref<MapLayersResponse>();
const loading = ref(false);
const error = ref('');
let listSeq = 0;
let detailSeq = 0;

const categoryOptions = [
  { label: '全部类别', value: 'all' },
  ...(['water', 'environment', 'growth_stage', 'device', 'data_quality'] as ReminderCategoryCode[])
    .map((code) => ({ label: reminderCategoryLabel[code], value: code })),
];
const levelOptions = [
  { label: '全部级别', value: 'all' },
  { label: '严重', value: 'critical' },
  { label: '预警', value: 'warning' },
  { label: '关注', value: 'attention' },
  { label: '提示', value: 'info' },
];
const plotOptions = computed(() => [
  { label: '全部地块', value: 'all' },
  ...features.value.map((item) => ({ label: String(item.plot_code), value: String(item.plot_id) })),
]);
const featureCollection = computed<MapFeatureCollection>(() =>
  (layer.value?.layers[0]?.feature_collection as MapFeatureCollection | undefined) ?? { type: 'FeatureCollection', features: [] },
);
const features = computed(() => featureCollection.value.features.map((feature) => feature.properties));

const filtered = computed(() => sortReminders(reminders.value.filter((item) =>
  (category.value === 'all' || item.category === category.value)
  && (level.value === 'all' || item.level === level.value)
  && (plotFilter.value === 'all' || item.affected_plot_ids.includes(plotFilter.value)),
)));
const stats = computed(() => categoryStats(reminders.value));
const selected = computed(() => filtered.value.find((item) => item.reminder_id === selectedId.value) ?? filtered.value[0]);
const selectedPlotId = computed(() => selected.value?.plot_id ?? selected.value?.affected_plot_ids[0]);
const evidenceOption = computed(() => buildEvidenceOption(detail.value));
const scopeText = computed(() => (scope.value === 'day' ? `${playback.currentDate} 当日仍在触发的提醒` : '全季提醒'));
/** 触发值的单位：优先取证据读数，其次从阈值文字里取（如"≥ 2 cm"）。 */
const observedUnit = computed(() => {
  const fromReadings = detail.value?.evidence_readings[0]?.unit;
  if (fromReadings) return fromReadings;
  return /-?\d+(?:\.\d+)?\s*(cm|°C|%|mm|小时|天)/.exec(selected.value?.threshold ?? '')?.[1] ?? '';
});

onMounted(initialize);

watch(() => [playback.currentDate, scope.value], () => {
  if (playback.currentDate) void load();
});

watch(selected, (value) => {
  if (value) void loadDetail(value.reminder_id);
  else detail.value = undefined;
});

async function initialize() {
  try {
    if (!playback.seasonStart) {
      const [dateData, scenario] = await Promise.all([fetchDates({ metricCode: 'water_level' }), fetchCurrentScenario()]);
      playback.initSeason({
        start: dateData.items[0],
        end: dateData.items[dateData.items.length - 1],
        defaultDate: scenario.default_date ?? dateData.items[dateData.items.length - 1],
      });
    }
    await load();
  } catch (currentError) {
    error.value = getApiErrorMessage(currentError, '预警提醒数据加载失败。');
  }
}

async function load() {
  const seq = ++listSeq;
  const date = playback.currentDate;
  loading.value = true;
  try {
    const [reminderData, layerData] = await Promise.all([
      fetchReminders(scope.value === 'day' ? { date } : {}),
      fetchMapLayers({ metricCode: 'water_level', observedAt: date }),
    ]);
    if (seq !== listSeq) return;
    reminders.value = reminderData.items;
    layer.value = layerData;
    error.value = '';
    if (!filtered.value.some((item) => item.reminder_id === selectedId.value)) {
      selectedId.value = filtered.value[0]?.reminder_id;
    }
  } catch (currentError) {
    if (seq === listSeq) error.value = getApiErrorMessage(currentError, '预警提醒数据加载失败。');
  } finally {
    if (seq === listSeq) loading.value = false;
  }
}

async function loadDetail(reminderId: string) {
  const seq = ++detailSeq;
  try {
    const data = await fetchReminderDetail(reminderId);
    if (seq === detailSeq) detail.value = data;
  } catch {
    if (seq === detailSeq) detail.value = undefined;
  }
}

function selectReminder(item: Reminder) {
  selectedId.value = item.reminder_id;
}

function selectPlotOnMap(properties: { plot_id?: string }) {
  if (!properties.plot_id) return;
  plotFilter.value = properties.plot_id;
}

function plotCodes(item: Reminder) {
  if (item.plot_code) return item.plot_code;
  return item.affected_plot_ids.map((id) => id.split('-').pop()).join('、') || '全场';
}

function formatTime(value?: string | null) {
  return value ? value.slice(5, 16).replace('T', ' ') : '--';
}
</script>

<template>
  <PageContainer>
    <template #actions>
      <div class="alert-scope" role="group" aria-label="范围">
        <button type="button" :class="{ 'is-active': scope === 'day' }" @click="scope = 'day'">当日活跃</button>
        <button type="button" :class="{ 'is-active': scope === 'season' }" @click="scope = 'season'">全季</button>
      </div>
    </template>

    <ErrorState v-if="error" :message="error" compact />

    <section class="alert-stats">
      <button
        v-for="item in stats"
        :key="item.category"
        type="button"
        class="alert-stat panel"
        :class="{ 'is-active': category === item.category }"
        :style="{ '--level-color': item.worstLevel ? reminderMeta(item.worstLevel).color : 'var(--rf-text-soft)' }"
        @click="category = category === item.category ? 'all' : item.category"
      >
        <span>{{ reminderCategoryLabel[item.category] }}</span>
        <strong>{{ item.total }}</strong>
        <small>{{ item.worstLevel ? `最高：${reminderMeta(item.worstLevel).label}` : '无提醒' }}</small>
      </button>
    </section>

    <section class="alert-filters panel">
      <label><span>类别</span><SelectControl v-model="category" :options="categoryOptions" :allow-empty="false" /></label>
      <label><span>级别</span><SelectControl v-model="level" :options="levelOptions" :allow-empty="false" /></label>
      <label><span>地块</span><SelectControl v-model="plotFilter" :options="plotOptions" :allow-empty="false" /></label>
      <p>{{ scopeText }}共 {{ filtered.length }} 条。提醒由可解释规则生成，只提醒不控制，需结合田间实际确认。</p>
    </section>

    <div class="alert-main">
      <section class="alert-list panel" aria-label="提醒列表">
        <EmptyState v-if="!loading && !filtered.length" compact description="当前范围没有提醒" />
        <ReminderCard
          v-for="item in filtered"
          :key="item.reminder_id"
          :reminder="item"
          :active="item.reminder_id === selected?.reminder_id"
          @select="selectReminder"
        />
      </section>

      <div class="alert-map">
        <CesiumMapPanel
          :height="460"
          :feature-collection="featureCollection"
          :loading="loading && !features.length"
          :selected-plot-id="selectedPlotId"
          :legend="layer?.legend"
          legend-title="田面水位"
          value-unit="cm"
          @plot-click="selectPlotOnMap"
        />
      </div>

      <section class="alert-detail panel" aria-label="提醒详情">
        <template v-if="selected">
          <header>
            <span class="alert-detail__level" :style="{ color: reminderMeta(selected.level).color, background: reminderMeta(selected.level).background }">
              {{ reminderMeta(selected.level).label }}
            </span>
            <h3>{{ selected.title }}</h3>
          </header>
          <p class="alert-detail__message">{{ selected.message }}</p>
          <dl>
            <div><dt>规则</dt><dd>{{ selected.rule_code }} · {{ detail?.rule.name ?? '--' }}</dd></div>
            <div><dt>阈值</dt><dd>{{ selected.threshold }}</dd></div>
            <div><dt>触发值</dt><dd>{{ selected.observed_value ?? '--' }}{{ selected.observed_value != null && observedUnit ? ` ${observedUnit}` : '' }}</dd></div>
            <div><dt>地块</dt><dd>{{ plotCodes(selected) }}</dd></div>
            <div><dt>生育期</dt><dd>{{ selected.stage_code ? (STAGE_NAMES[selected.stage_code] ?? selected.stage_code) : '--' }}</dd></div>
            <div><dt>时间</dt><dd>{{ formatTime(selected.triggered_at) }} 触发 · {{ selected.resolved_at ? `${formatTime(selected.resolved_at)} 解除（提醒 ${formatDuration(selected)}）` : '未解除' }}</dd></div>
          </dl>
          <div class="alert-detail__suggest">{{ selected.suggestion }}</div>
          <h4>触发读数</h4>
          <EChartView v-if="detail?.evidence_readings.length" :option="evidenceOption" :height="150" />
          <p v-else class="alert-detail__note">该提醒的依据为日均值或质量问题记录，见下方追溯信息。</p>
          <p class="alert-detail__note">
            依据：{{ detail?.rule.reference ?? '--' }}<br>
            数据来源：{{ sourceLabel(selected.evidence.data_source_id) }}
            <span v-if="selected.evidence.batch_id" :title="selected.evidence.batch_id">· 批次 {{ shortBatchId(selected.evidence.batch_id) }}</span>
          </p>
          <div v-if="selected.plot_id" class="alert-detail__actions">
            <button type="button" @click="router.push(`/plot-detail/${encodeURIComponent(selected.plot_id)}`)">查看画像</button>
            <button type="button" @click="router.push(buildMapTwinLocation(selected.plot_id))">在地图中定位</button>
          </div>
        </template>
        <EmptyState v-else compact description="选择左侧提醒查看详情" />
      </section>
    </div>

    <!-- 当日模式下明细与左侧列表是同一批提醒，只在"全季"模式显示（U09）。 -->
    <section v-if="scope === 'season'" class="alert-table panel">
      <h3 class="section-title">全季明细（{{ filtered.length }} 条）</h3>
      <div class="alert-table__scroll">
        <table>
          <thead>
            <tr><th>触发时间</th><th>级别</th><th>类别</th><th>地块</th><th>规则</th><th>标题</th><th>提醒时长</th></tr>
          </thead>
          <tbody>
            <tr
              v-for="item in filtered"
              :key="item.reminder_id"
              :class="{ 'is-active': item.reminder_id === selected?.reminder_id }"
              @click="selectReminder(item)"
            >
              <td class="num">{{ formatTime(item.triggered_at) }}</td>
              <td><span :style="{ color: reminderMeta(item.level).color }">{{ reminderMeta(item.level).label }}</span></td>
              <td>{{ reminderCategoryLabel[item.category] }}</td>
              <td>{{ plotCodes(item) }}</td>
              <td>{{ item.rule_code }}</td>
              <td>{{ item.title }}</td>
              <td>{{ formatDuration(item) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  </PageContainer>
</template>

<style scoped>
.alert-scope,
.alert-date {
  display: inline-flex;
  align-items: center;
  overflow: hidden;
  border: 1px solid var(--rf-border);
  border-radius: var(--rf-radius);
  background: var(--rf-surface);
}

.alert-scope button {
  padding: 6px 12px;
  border: 0;
  background: transparent;
  color: var(--rf-text-muted);
  cursor: pointer;
  font-size: 13px;
}

.alert-scope button.is-active {
  background: var(--rf-primary-soft);
  color: var(--rf-primary);
  font-weight: 650;
}

.alert-date {
  gap: 6px;
  padding: 2px 4px;
}

.alert-date button {
  display: grid;
  width: 28px;
  height: 28px;
  place-items: center;
  border: 0;
  background: transparent;
  color: var(--rf-text);
  cursor: pointer;
}

.alert-date strong {
  font-variant-numeric: tabular-nums;
}

.alert-stats {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 12px;
  margin-top: 16px;
}

.alert-stat {
  display: grid;
  gap: 2px;
  padding: 12px 14px;
  border-top: 3px solid var(--level-color);
  color: var(--rf-text);
  cursor: pointer;
  text-align: left;
}

.alert-stat.is-active {
  border-color: var(--level-color);
  background: var(--rf-bg-subtle);
}

.alert-stat span {
  color: var(--rf-text-muted);
  font-size: 13px;
}

.alert-stat strong {
  font-size: 26px;
  font-variant-numeric: tabular-nums;
}

.alert-stat small {
  color: var(--rf-text-soft);
  font-size: 12px;
}

.alert-filters {
  display: grid;
  grid-template-columns: repeat(3, minmax(150px, 200px)) 1fr;
  align-items: end;
  gap: 12px;
  margin-top: 12px;
  padding: 12px 16px;
}

.alert-filters label {
  display: grid;
  gap: 4px;
  color: var(--rf-text-muted);
  font-size: 12px;
}

.alert-filters p {
  margin: 0;
  color: var(--rf-text-soft);
  font-size: 12px;
}

.alert-main {
  display: grid;
  grid-template-columns: 300px minmax(0, 1fr) 340px;
  gap: 12px;
  margin-top: 12px;
}

.alert-list {
  display: grid;
  align-content: start;
  gap: 6px;
  max-height: 462px;
  padding: 10px;
  overflow: auto;
}

.alert-map {
  min-width: 0;
}

.alert-detail {
  display: grid;
  align-content: start;
  gap: 8px;
  max-height: 462px;
  padding: 14px;
  overflow: auto;
  font-size: 13px;
}

.alert-detail header {
  display: grid;
  gap: 6px;
}

.alert-detail header h3 {
  margin: 0;
  font-size: 16px;
}

.alert-detail__level {
  justify-self: start;
  padding: 1px 8px;
  border-radius: var(--rf-radius-tag);
  font-size: 12px;
  font-weight: 650;
}

.alert-detail__message {
  margin: 0;
  color: var(--rf-text-muted);
}

.alert-detail dl {
  display: grid;
  gap: 4px;
  margin: 0;
}

.alert-detail dl div {
  display: grid;
  grid-template-columns: 56px 1fr;
  gap: 8px;
}

.alert-detail dt {
  color: var(--rf-text-muted);
}

.alert-detail dd {
  margin: 0;
}

.alert-detail__suggest {
  padding: 8px 10px;
  border-radius: var(--rf-radius);
  background: var(--rf-rice-gold-soft);
  color: #5c4410;
}

.alert-detail h4 {
  margin: 4px 0 0;
  font-size: 13px;
}

.alert-detail__note {
  margin: 0;
  color: var(--rf-text-soft);
  font-size: 12px;
  line-height: 1.6;
}

.alert-detail__actions {
  display: flex;
  gap: 8px;
}

.alert-detail__actions button {
  flex: 1;
  padding: 6px 8px;
  border: 1px solid var(--rf-primary);
  border-radius: var(--rf-radius);
  background: var(--rf-surface);
  color: var(--rf-primary);
  cursor: pointer;
  font-size: 12px;
  font-weight: 650;
}

.alert-table {
  margin-top: 12px;
  padding: 16px;
}

.alert-table__scroll {
  max-height: 360px;
  margin-top: 10px;
  overflow: auto;
}

.alert-table table {
  width: 100%;
  min-width: 720px;
  border-collapse: collapse;
  font-size: 13px;
}

.alert-table th,
.alert-table td {
  padding: 8px 10px;
  border-bottom: 1px solid var(--rf-border-soft);
  text-align: left;
}

.alert-table th,
.alert-table td.num,
.alert-table td:nth-child(2),
.alert-table td:nth-child(3) {
  white-space: nowrap;
}

.alert-table th {
  position: sticky;
  top: 0;
  background: var(--rf-surface);
  color: var(--rf-text-muted);
  font-weight: 600;
}

.alert-table tbody tr {
  cursor: pointer;
}

.alert-table tbody tr:hover,
.alert-table tbody tr.is-active {
  background: var(--rf-primary-soft);
}

.alert-table .num {
  font-variant-numeric: tabular-nums;
}

@media (max-width: 1280px) {
  .alert-main {
    grid-template-columns: 280px minmax(0, 1fr);
  }

  .alert-detail {
    grid-column: 1 / -1;
    max-height: none;
  }
}

@media (max-width: 900px) {
  .alert-stats {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .alert-filters,
  .alert-main {
    grid-template-columns: 1fr;
  }
}
</style>
