<template>
  <!-- 全站共享状态条（设计规范"顶栏全局状态条"）：回放日期与播放、对照田生育期、数据模式、设备在线、当日提醒。 -->
  <div class="status-bar" aria-label="全局状态">
    <div class="status-bar__date" role="group" aria-label="回放日期">
      <button type="button" aria-label="前一天" :disabled="!playback.currentDate" @click="stepDate(-1)"><ChevronLeft :size="15" /></button>
      <strong :title="`季节 ${playback.seasonStart} 至 ${playback.seasonEnd}`">{{ playback.currentDate || '--' }}</strong>
      <button type="button" aria-label="后一天" :disabled="!playback.currentDate" @click="stepDate(1)"><ChevronRight :size="15" /></button>
      <button
        type="button"
        class="status-bar__play"
        :aria-label="playback.playing ? '暂停回放' : '播放回放'"
        :title="playback.playing ? '暂停回放' : '从当前日期开始逐日回放'"
        :disabled="!playback.currentDate"
        @click="playback.toggle()"
      >
        <Pause v-if="playback.playing" :size="13" />
        <Play v-else :size="13" />
      </button>
    </div>
    <span v-if="overview?.baseline_stage?.stage_name" class="status-bar__chip status-bar__chip--stage" title="对照田 A01 当日生育期">
      <Sprout :size="14" />{{ overview.baseline_stage.stage_name }}
    </span>
    <span class="status-bar__chip status-bar__chip--mode" :title="mode.simulated ? '全部数据由程序生成，不是真实采集' : '真实传感器数据'">
      {{ mode.simulated ? '模拟数据' : '真实数据' }}
    </span>
    <span v-if="overview?.device_summary" class="status-bar__chip status-bar__chip--hide-sm" :class="{ 'is-alert': overview.device_summary.online < overview.device_summary.total }">
      <Cpu :size="14" />设备 {{ overview.device_summary.online }}/{{ overview.device_summary.total }}
    </span>
    <RouterLink
      to="/warnings"
      class="status-bar__chip status-bar__chip--link"
      :class="{ 'is-alert': alertLevel }"
      :style="alertLevel ? { color: reminderMeta(alertLevel).color, borderColor: reminderMeta(alertLevel).border, background: reminderMeta(alertLevel).background } : undefined"
      title="当日仍在触发的提醒，点击进入预警提醒"
    >
      <AlertTriangle :size="14" />提醒 {{ overview?.reminder_summary?.open ?? 0 }}
    </RouterLink>
  </div>
</template>

<script setup lang="ts">
import { AlertTriangle, ChevronLeft, ChevronRight, Cpu, Pause, Play, Sprout } from 'lucide-vue-next';
import { computed, onMounted, ref, watch } from 'vue';

import { fetchCurrentScenario, fetchDates, fetchScenarioOverview } from '@/api';
import { dataModeInfo } from '@/services/reportExport';
import { usePlaybackStore } from '@/stores/playback';
import type { ScenarioOverviewResponse } from '@/types/api';
import { reminderMeta } from '@/utils/status';

const playback = usePlaybackStore();
const overview = ref<ScenarioOverviewResponse>();
let seq = 0;

const mode = computed(() => dataModeInfo(overview.value?.data_mode ?? overview.value?.scenario.data_mode));
const alertLevel = computed(() => {
  const levels = overview.value?.reminder_summary?.by_level ?? {};
  return (['critical', 'warning', 'attention'] as const).find((level) => levels[level]) ?? null;
});

function stepDate(days: number) {
  playback.pause();
  playback.step(days);
}

/** 任何页面直接打开时都先初始化季节与默认日期，避免各页各自回退到"季末"（U17）。 */
async function ensureSeason() {
  if (playback.seasonStart) return;
  const [dates, scenario] = await Promise.all([fetchDates({ metricCode: 'water_level' }), fetchCurrentScenario()]);
  if (playback.seasonStart || !dates.items.length) return;
  playback.initSeason({
    start: dates.items[0],
    end: dates.items[dates.items.length - 1],
    defaultDate: scenario.default_date ?? dates.items[dates.items.length - 1],
  });
}

async function loadOverview(date: string) {
  const current = ++seq;
  try {
    const data = await fetchScenarioOverview(undefined, date);
    if (current === seq) overview.value = data;
  } catch {
    // 状态条只是概览，失败时保留上一次的值，不打断页面。
  }
}

onMounted(() => {
  void ensureSeason().catch(() => undefined);
});

watch(() => playback.currentDate, (date) => {
  if (date) void loadOverview(date);
}, { immediate: true });
</script>

<style scoped>
.status-bar {
  display: flex;
  flex-wrap: nowrap;
  align-items: center;
  gap: 6px;
  min-width: 0;
}

.status-bar__date {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  padding: 2px;
  border: 1px solid var(--rf-border);
  border-radius: var(--rf-radius);
  background: var(--rf-surface);
}

.status-bar__date button {
  display: grid;
  width: 26px;
  height: 26px;
  place-items: center;
  border: 0;
  border-radius: 6px;
  background: transparent;
  color: var(--rf-text);
  cursor: pointer;
}

.status-bar__date button:hover:not(:disabled) {
  background: var(--rf-bg-subtle);
}

.status-bar__date button:disabled {
  cursor: not-allowed;
  opacity: 0.4;
}

.status-bar__date strong {
  padding: 0 4px;
  font-size: 13px;
  font-variant-numeric: tabular-nums;
}

.status-bar__date .status-bar__play {
  margin-left: 2px;
  background: var(--rf-primary);
  color: #fff;
}

.status-bar__date .status-bar__play:hover:not(:disabled) {
  background: var(--rf-primary-hover);
}

.status-bar__chip {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  height: 28px;
  padding: 0 9px;
  border: 1px solid var(--rf-border-soft);
  border-radius: var(--rf-radius);
  color: var(--rf-text-muted);
  font-size: 12px;
  white-space: nowrap;
}

.status-bar__chip--stage {
  border-color: transparent;
  background: var(--rf-rice-gold-soft);
  color: #7a5a12;
  font-weight: 650;
}

.status-bar__chip--mode {
  border-color: var(--rf-rice-gold);
  color: #7a5a12;
}

.status-bar__chip.is-alert {
  font-weight: 650;
}

.status-bar__chip--link {
  text-decoration: none;
}

.status-bar__chip--link:hover {
  border-color: var(--rf-border);
}

@media (max-width: 760px) {
  .status-bar__chip--stage,
  .status-bar__chip--hide-sm {
    display: none;
  }
}

@media (max-width: 480px) {
  .status-bar__chip--mode {
    display: none;
  }
}
</style>
