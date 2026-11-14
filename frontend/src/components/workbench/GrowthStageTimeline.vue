<template>
  <section class="timeline" aria-label="生育期时间轴与历史回放">
    <div class="timeline__controls">
      <button type="button" class="timeline__btn" aria-label="前一天" :disabled="!currentDate" @click="emit('step', -1)">
        <ChevronLeft :size="16" />
      </button>
      <button type="button" class="timeline__btn timeline__btn--play" :aria-label="playing ? '暂停回放' : '播放回放'" @click="emit('toggle')">
        <Pause v-if="playing" :size="16" />
        <Play v-else :size="16" />
      </button>
      <button type="button" class="timeline__btn" aria-label="后一天" :disabled="!currentDate" @click="emit('step', 1)">
        <ChevronRight :size="16" />
      </button>
      <div class="timeline__speed" role="group" aria-label="回放速度">
        <button
          v-for="option in speeds"
          :key="option"
          type="button"
          :class="{ 'is-active': speed === option }"
          :aria-pressed="speed === option"
          @click="emit('speed', option)"
        >
          {{ option }}×
        </button>
      </div>
      <strong class="timeline__date">{{ currentDate || '--' }}</strong>
      <span v-if="currentStageName" class="timeline__stage">{{ currentStageName }}</span>
      <button v-if="defaultDate && currentDate !== defaultDate" type="button" class="timeline__link" @click="emit('reset')">
        回到默认日 {{ defaultDate.slice(5) }}
      </button>
      <div class="timeline__legend">
        <span><i class="timeline__flag-icon" />农事</span>
        <span><i class="timeline__bar-icon" />当日提醒</span>
      </div>
    </div>

    <div
      ref="trackRef"
      class="timeline__track"
      tabindex="0"
      role="slider"
      :aria-valuemin="0"
      :aria-valuemax="totalDays - 1"
      :aria-valuenow="currentIndex"
      :aria-valuetext="currentDate"
      aria-label="回放日期"
      @click="seekFromPointer"
      @keydown.left.prevent="emit('step', -1)"
      @keydown.right.prevent="emit('step', 1)"
    >
      <div class="timeline__flags">
        <span
          v-for="group in eventGroups"
          :key="group.date"
          class="timeline__flag"
          :style="{ left: `${group.left + dayWidth / 2}%` }"
          :title="`${group.date}：${group.events.map((event) => event.event_name).join('、')}`"
        />
      </div>
      <div class="timeline__band">
        <span
          v-for="segment in baselineSegments"
          :key="`b-${segment.stageCode}-${segment.startDate}`"
          class="timeline__segment"
          :style="{ left: `${segment.left}%`, width: `${segment.width}%`, background: segment.color }"
          :title="`${segment.stageName}：${segment.startDate} 至 ${segment.endDate}`"
        >
          <em v-if="segment.width > 9">{{ segment.stageName }}</em>
        </span>
      </div>
      <div v-if="plotSegments.length" class="timeline__band timeline__band--plot">
        <span
          v-for="segment in plotSegments"
          :key="`p-${segment.stageCode}-${segment.startDate}`"
          class="timeline__segment"
          :style="{ left: `${segment.left}%`, width: `${segment.width}%`, background: segment.color }"
          :title="`${plotLabel} ${segment.stageName}：${segment.startDate} 至 ${segment.endDate}`"
        />
      </div>
      <div class="timeline__bars">
        <span
          v-for="bar in reminderBars"
          :key="bar.date"
          :style="{ left: `${bar.left}%`, width: `${dayWidth}%`, height: `${bar.height}%`, background: bar.color }"
          :title="`${bar.date}：${bar.total} 条提醒`"
        />
      </div>
      <span v-if="currentDate" class="timeline__cursor" :style="{ left: `${cursorLeft}%` }" />
    </div>
    <div class="timeline__ticks">
      <span v-for="tick in ticks" :key="tick.date" :style="{ left: `${tick.left}%` }">{{ tick.label }}</span>
    </div>
    <p class="timeline__note">
      上方色带为对照田 A01 生育期<span v-if="plotSegments.length">，下方细带为 {{ plotLabel }}</span>；点击时间轴或用 ← → 键切换日期。
    </p>
  </section>
</template>

<script setup lang="ts">
import { ChevronLeft, ChevronRight, Pause, Play } from 'lucide-vue-next';
import { computed, ref } from 'vue';

import {
  addDays,
  datePercent,
  dayWidthPercent,
  daysBetween,
  groupEventsByDay,
  stageOn,
  stageSegments,
  type StageLike,
} from '@/services/playback';
import type { PlaybackSpeed } from '@/stores/playback';
import type { FarmEvent, TimelineResponse } from '@/types/api';
import { reminderMeta } from '@/utils/status';

const props = withDefaults(defineProps<{
  start: string;
  end: string;
  currentDate: string;
  defaultDate?: string;
  baselineStages: StageLike[];
  plotStages?: StageLike[];
  plotLabel?: string;
  events?: FarmEvent[];
  reminderCounts?: TimelineResponse['reminder_counts'];
  playing?: boolean;
  speed?: PlaybackSpeed;
}>(), {
  defaultDate: '',
  plotStages: () => [],
  plotLabel: '选中地块',
  events: () => [],
  reminderCounts: () => [],
  playing: false,
  speed: 1,
});

const emit = defineEmits<{
  seek: [date: string];
  step: [days: number];
  toggle: [];
  speed: [speed: PlaybackSpeed];
  reset: [];
}>();

const speeds: PlaybackSpeed[] = [1, 2, 4];
const trackRef = ref<HTMLDivElement>();

const totalDays = computed(() => (props.start && props.end ? daysBetween(props.start, props.end) + 1 : 1));
const currentIndex = computed(() => (props.currentDate && props.start ? daysBetween(props.start, props.currentDate) : 0));
const dayWidth = computed(() => dayWidthPercent(props.start, props.end));
const cursorLeft = computed(() => datePercent(props.currentDate, props.start, props.end) + dayWidth.value / 2);
const baselineSegments = computed(() => (props.start ? stageSegments(props.baselineStages, props.start, props.end) : []));
const plotSegments = computed(() => (props.start && props.plotStages.length ? stageSegments(props.plotStages, props.start, props.end) : []));
const eventGroups = computed(() => (props.start ? groupEventsByDay(props.events, props.start, props.end) : []));
const currentStageName = computed(() => {
  const stages = props.plotStages.length ? props.plotStages : props.baselineStages;
  return props.currentDate ? stageOn(stages, props.currentDate)?.stage_name : undefined;
});

const reminderBars = computed(() => {
  const max = Math.max(1, ...props.reminderCounts.map((item) => item.total));
  return props.reminderCounts
    .filter((item) => item.total > 0)
    .map((item) => {
      const levels = item.by_level ?? {};
      const worst = levels.critical ? 'critical' : levels.warning ? 'warning' : levels.attention ? 'attention' : 'info';
      return {
        date: item.date,
        total: item.total,
        left: datePercent(item.date, props.start, props.end),
        height: 25 + (item.total / max) * 75,
        color: reminderMeta(worst).color,
      };
    });
});

const ticks = computed(() => {
  if (!props.start) return [];
  const result = [{ date: props.start, label: props.start.slice(5), left: 0 }];
  let cursor = `${props.start.slice(0, 8)}01`;
  for (let guard = 0; guard < 12; guard += 1) {
    cursor = addDays(`${cursor.slice(0, 8)}28`, 4).slice(0, 8) + '01';
    if (daysBetween(cursor, props.end) < 0) break;
    result.push({ date: cursor, label: `${Number(cursor.slice(5, 7))} 月`, left: datePercent(cursor, props.start, props.end) });
  }
  return result;
});

function seekFromPointer(event: MouseEvent) {
  const rect = trackRef.value?.getBoundingClientRect();
  if (!rect || !props.start) return;
  const ratio = Math.min(Math.max((event.clientX - rect.left) / rect.width, 0), 0.9999);
  emit('seek', addDays(props.start, Math.floor(ratio * totalDays.value)));
}
</script>

<style scoped>
.timeline {
  display: grid;
  gap: 6px;
  min-width: 0;
}

.timeline__controls {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  font-size: 13px;
}

.timeline__btn {
  display: grid;
  width: 30px;
  height: 30px;
  place-items: center;
  border: 1px solid var(--rf-border);
  border-radius: var(--rf-radius);
  background: var(--rf-surface);
  color: var(--rf-text);
  cursor: pointer;
}

.timeline__btn--play {
  border-color: var(--rf-primary);
  background: var(--rf-primary);
  color: #fff;
}

.timeline__btn:disabled {
  cursor: not-allowed;
  opacity: 0.5;
}

.timeline__speed {
  display: inline-flex;
  overflow: hidden;
  border: 1px solid var(--rf-border);
  border-radius: var(--rf-radius);
}

.timeline__speed button {
  padding: 4px 8px;
  border: 0;
  background: var(--rf-surface);
  color: var(--rf-text-muted);
  cursor: pointer;
  font-size: 12px;
}

.timeline__speed button.is-active {
  background: var(--rf-primary-soft);
  color: var(--rf-primary);
  font-weight: 650;
}

.timeline__date {
  color: var(--rf-text);
  font-size: 15px;
  font-variant-numeric: tabular-nums;
}

.timeline__stage {
  padding: 1px 8px;
  border-radius: var(--rf-radius-tag);
  background: var(--rf-rice-gold-soft);
  color: #7a5a12;
  font-size: 12px;
  font-weight: 650;
}

.timeline__link {
  border: 0;
  background: none;
  color: var(--rf-primary);
  cursor: pointer;
  font-size: 12px;
}

.timeline__legend {
  display: flex;
  gap: 12px;
  margin-left: auto;
  color: var(--rf-text-muted);
  font-size: 12px;
}

.timeline__flag-icon,
.timeline__bar-icon {
  display: inline-block;
  margin-right: 4px;
  vertical-align: -1px;
}

.timeline__flag-icon {
  width: 0;
  height: 0;
  border-right: 5px solid transparent;
  border-left: 5px solid transparent;
  border-top: 8px solid var(--rf-primary-dark);
}

.timeline__bar-icon {
  width: 4px;
  height: 10px;
  background: var(--rf-status-warning);
}

.timeline__track {
  position: relative;
  height: 64px;
  border-radius: var(--rf-radius);
  background: var(--rf-bg-subtle);
  cursor: pointer;
  outline-offset: 2px;
}

.timeline__flags {
  position: absolute;
  inset: 0 0 auto;
  height: 10px;
}

.timeline__flag {
  position: absolute;
  top: 0;
  width: 0;
  height: 0;
  border-right: 4px solid transparent;
  border-left: 4px solid transparent;
  border-top: 7px solid var(--rf-primary-dark);
  transform: translateX(-50%);
}

.timeline__band {
  position: absolute;
  top: 11px;
  right: 0;
  left: 0;
  height: 20px;
}

.timeline__band--plot {
  top: 33px;
  height: 7px;
}

.timeline__segment {
  position: absolute;
  top: 0;
  bottom: 0;
  overflow: hidden;
  border-right: 1px solid rgba(255, 255, 255, 0.7);
}

.timeline__segment em {
  display: block;
  padding: 0 4px;
  color: #fff;
  font-size: 11px;
  font-style: normal;
  font-weight: 650;
  line-height: 20px;
  text-shadow: 0 1px 2px rgba(0, 0, 0, 0.35);
  white-space: nowrap;
}

.timeline__bars {
  position: absolute;
  right: 0;
  bottom: 2px;
  left: 0;
  height: 20px;
}

.timeline__bars span {
  position: absolute;
  bottom: 0;
  min-width: 2px;
  border-radius: 1px 1px 0 0;
  opacity: 0.85;
}

.timeline__cursor {
  position: absolute;
  top: -3px;
  bottom: -3px;
  width: 2px;
  background: var(--rf-text);
  box-shadow: 0 0 0 2px rgba(255, 255, 255, 0.85);
  transform: translateX(-1px);
  pointer-events: none;
}

.timeline__ticks {
  position: relative;
  height: 14px;
  color: var(--rf-text-muted);
  font-size: 11px;
}

.timeline__ticks span {
  position: absolute;
  white-space: nowrap;
}

.timeline__note {
  margin: 0;
  color: var(--rf-text-soft);
  font-size: 11px;
}

html.rf-print .timeline__btn,
html.rf-print .timeline__speed,
html.rf-print .timeline__link {
  display: none;
}
</style>
