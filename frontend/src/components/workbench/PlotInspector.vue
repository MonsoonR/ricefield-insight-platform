<template>
  <section class="inspector" aria-label="地块详情">
    <template v-if="feature">
      <header class="inspector__head">
        <div>
          <p class="inspector__region">{{ feature.region }}</p>
          <h3>{{ feature.plot_code }}</h3>
        </div>
        <div class="inspector__head-side">
          <span v-if="feature.stage_name" class="inspector__stage">{{ feature.stage_name }}</span>
          <button type="button" class="inspector__link no-print" @click="emit('open-profile', feature.plot_id ?? '')">
            地块画像 <ArrowUpRight :size="13" />
          </button>
        </div>
      </header>

      <div class="inspector__water">
        <span class="inspector__label">田面水位 · {{ currentDate }}</span>
        <strong>
          {{ waterValueText }}<small v-if="waterValue !== null"> cm</small>
        </strong>
        <span v-if="band" class="inspector__band" :class="`is-${waterStatus.tone}`">
          目标 {{ band.min }} ~ {{ band.max }} cm（{{ band.target_name }}）· {{ waterStatus.text }}
        </span>
        <EChartView v-if="waterSeries?.points.length" :option="sparkline" :height="58" />
      </div>

      <dl class="inspector__grid">
        <div v-for="item in facts" :key="item.label">
          <dt>{{ item.label }}</dt>
          <dd>{{ item.value }}</dd>
        </div>
      </dl>

      <div class="inspector__reminders">
        <div class="inspector__subhead">
          <span>当日提醒</span>
          <span class="inspector__count" :title="sharedCount ? '全场提醒（如低温冷害）覆盖所有地块，地图上不逐块高亮' : undefined">{{ reminderCountText }}</span>
        </div>
        <p v-if="!reminders.length" class="inspector__empty">该地块当日没有未解除的提醒。</p>
        <ReminderCard
          v-for="item in reminders.slice(0, maxReminders)"
          :key="item.reminder_id"
          :reminder="item"
          compact
          @select="emit('select-reminder', $event)"
        />
        <button
          v-if="reminders.length > maxReminders"
          type="button"
          class="inspector__more"
          @click="emit('select-reminder', reminders[maxReminders])"
        >
          另有 {{ reminders.length - maxReminders }} 条，在预警提醒页查看
        </button>
      </div>

      <p class="inspector__source">数据来源：模拟田间节点 / 模拟气象站（模拟数据，非实测）</p>
    </template>
    <p v-else class="inspector__empty">在地图或左侧列表中选择地块。</p>
  </section>
</template>

<script setup lang="ts">
import { ArrowUpRight } from 'lucide-vue-next';
import { computed } from 'vue';

import EChartView from '@/components/base/EChartView.vue';
import ReminderCard from '@/components/base/ReminderCard.vue';
import type { MapFeatureProperties } from '@/services/mapAnalysis';
import { buildWaterLevelOption } from '@/services/overviewCharts';
import type { MetricSeries, PlotSummaryResponse, Reminder } from '@/types/api';

const props = withDefaults(defineProps<{
  feature?: MapFeatureProperties;
  summary?: PlotSummaryResponse;
  waterSeries?: MetricSeries;
  reminders: Reminder[];
  currentDate: string;
  /** 最多直接列出几条提醒，其余给出条数与入口。 */
  maxReminders?: number;
}>(), {
  feature: undefined,
  summary: undefined,
  waterSeries: undefined,
  maxReminders: 3,
});

const emit = defineEmits<{
  'open-profile': [plotId: string];
  'select-reminder': [reminder: Reminder];
}>();

const waterPoint = computed(() => props.waterSeries?.points.find((point) => point.observed_at === props.currentDate));
const waterValue = computed(() => (typeof waterPoint.value?.value === 'number' ? waterPoint.value.value : null));
const waterValueText = computed(() => (waterValue.value === null ? '无数据' : waterValue.value.toFixed(1)));
const band = computed(() => props.waterSeries?.target_band?.find((item) => item.date === props.currentDate));
const waterStatus = computed(() => {
  if (waterValue.value === null || !band.value) return { tone: 'empty', text: '无法判断' };
  if (waterValue.value < band.value.min) return { tone: 'low', text: '低于目标' };
  if (waterValue.value > band.value.max) return { tone: 'high', text: '高于目标' };
  return { tone: 'ok', text: '在目标内' };
});

// 地块角标只算本地块提醒；全场提醒（plot_id 为空，如低温冷害）单独计数，避免与角标对不上。
const sharedCount = computed(() => props.reminders.filter((item) => !item.plot_id).length);
const reminderCountText = computed(() => {
  const own = props.reminders.length - sharedCount.value;
  return sharedCount.value ? `本地块 ${own} 条 · 全场 ${sharedCount.value} 条` : `${own} 条`;
});

const sparklineSeries = computed<MetricSeries | undefined>(() => {
  if (!props.waterSeries) return undefined;
  const points = props.waterSeries.points.filter((point) => point.observed_at <= props.currentDate).slice(-7);
  return { ...props.waterSeries, points };
});
const sparkline = computed(() => buildWaterLevelOption(sparklineSeries.value, undefined, true));

function latest(metricCode: string) {
  return props.summary?.latest_observations.find((item) => item.metric_code === metricCode);
}

function show(metricCode: string, digits = 1) {
  const item = latest(metricCode);
  if (!item || item.value === null || item.value === undefined) return '--';
  const value = typeof item.value === 'number' ? item.value.toFixed(digits) : item.value;
  return `${value} ${item.unit}`;
}

const facts = computed(() => [
  { label: '气温', value: show('air_temperature') },
  { label: '空气湿度', value: show('air_humidity', 0) },
  { label: '水温', value: show('water_temperature') },
  { label: '降水', value: show('rainfall') },
  { label: '长势指数', value: show('crop_growth', 2).replace(' 指数', '') },
  { label: '有效积温', value: show('accumulated_temperature', 0) },
  { label: '预计抽穗', value: props.summary?.expected_heading_date?.slice(5) ?? '--' },
  { label: '设备', value: props.summary?.plot.device_ids?.[0]?.split('-').slice(-2).join('-') ?? '--' },
]);
</script>

<style scoped>
.inspector {
  display: grid;
  align-content: start;
  gap: 12px;
  min-height: 0;
  overflow: auto;
}

.inspector__head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
}

.inspector__region {
  margin: 0;
  color: var(--rf-text-muted);
  font-size: 12px;
}

.inspector__head h3 {
  margin: 0;
  font-size: 22px;
  line-height: 1.2;
}

.inspector__stage {
  padding: 2px 8px;
  border-radius: var(--rf-radius-tag);
  background: var(--rf-rice-gold-soft);
  color: #7a5a12;
  font-size: 12px;
  font-weight: 650;
}

.inspector__water {
  display: grid;
  gap: 2px;
  padding: 10px 12px;
  border-left: 3px solid var(--rf-water);
  border-radius: 0 var(--rf-radius) var(--rf-radius) 0;
  background: var(--rf-water-soft);
}

.inspector__label {
  color: var(--rf-text-muted);
  font-size: 12px;
}

.inspector__water strong {
  color: var(--rf-water);
  font-size: 28px;
  font-variant-numeric: tabular-nums;
  line-height: 1.2;
}

.inspector__water small {
  font-size: 13px;
  font-weight: 500;
}

.inspector__band {
  font-size: 12px;
}

.inspector__band.is-ok { color: var(--rf-status-normal); }
.inspector__band.is-low { color: var(--rf-status-warning); }
.inspector__band.is-high { color: var(--rf-water); }
.inspector__band.is-empty { color: var(--rf-text-muted); }

.inspector__grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8px 10px;
  margin: 0;
}

.inspector__more {
  padding: 2px 0;
  border: 0;
  background: none;
  color: var(--rf-primary);
  cursor: pointer;
  font-size: 12px;
  text-align: left;
}

.inspector__grid div {
  display: grid;
  gap: 1px;
}

.inspector__grid dt {
  color: var(--rf-text-muted);
  font-size: 12px;
}

.inspector__grid dd {
  margin: 0;
  font-size: 14px;
  font-variant-numeric: tabular-nums;
  font-weight: 650;
}

.inspector__reminders {
  display: grid;
  gap: 6px;
}

.inspector__subhead {
  display: flex;
  justify-content: space-between;
  font-size: 13px;
  font-weight: 650;
}

.inspector__count {
  color: var(--rf-text-muted);
  font-weight: 500;
}

.inspector__empty {
  margin: 0;
  color: var(--rf-text-muted);
  font-size: 12px;
}

.inspector__head-side {
  display: grid;
  justify-items: end;
  gap: 6px;
}

.inspector__link {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  padding: 0;
  border: 0;
  background: none;
  color: var(--rf-primary);
  cursor: pointer;
  font-size: 12px;
  font-weight: 650;
}

.inspector__link:hover {
  text-decoration: underline;
}

.inspector__source {
  margin: 0;
  color: var(--rf-text-soft);
  font-size: 11px;
}
</style>
