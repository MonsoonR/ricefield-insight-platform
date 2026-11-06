<template>
  <section class="plot-rail" aria-label="地块列表">
    <header class="plot-rail__head">
      <h3>地块</h3>
      <span>{{ metricName }}</span>
    </header>
    <ul class="plot-rail__list">
      <li v-for="item in items" :key="item.plot_id">
        <button
          type="button"
          class="plot-rail__item"
          :class="{ 'is-selected': item.plot_id === selectedPlotId }"
          :aria-pressed="item.plot_id === selectedPlotId"
          @click="emit('select', item.plot_id ?? '')"
        >
          <span class="plot-rail__swatch" :style="{ background: item.fill_color ?? '#CFD6D1' }" />
          <span class="plot-rail__main">
            <strong>{{ item.plot_code }}</strong>
            <small>{{ item.stage_name ?? '--' }}</small>
          </span>
          <span class="plot-rail__value">
            {{ formatValue(item.value) }}<small v-if="hasValue(item.value)"> {{ unit }}</small>
          </span>
          <span
            v-if="item.open_reminder_count"
            class="plot-rail__dot"
            :style="{ background: reminderMeta(item.max_reminder_level).color }"
            :title="`${item.open_reminder_count} 条提醒`"
          >{{ item.open_reminder_count }}</span>
        </button>
      </li>
    </ul>
  </section>
</template>

<script setup lang="ts">
import type { MapFeatureProperties } from '@/services/mapAnalysis';
import { reminderMeta } from '@/utils/status';

defineProps<{
  items: MapFeatureProperties[];
  selectedPlotId?: string;
  metricName: string;
  unit?: string | null;
}>();

const emit = defineEmits<{ select: [plotId: string] }>();

function hasValue(value: unknown) {
  return value !== null && value !== undefined && value !== '';
}

function formatValue(value: unknown) {
  if (!hasValue(value)) return '无数据';
  return typeof value === 'number' ? String(Number(value.toFixed(2))) : String(value);
}
</script>

<style scoped>
.plot-rail {
  display: grid;
  grid-template-rows: auto 1fr;
  min-height: 0;
}

.plot-rail__head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  padding: 0 4px 8px;
}

.plot-rail__head h3 {
  margin: 0;
  font-size: 15px;
}

.plot-rail__head span {
  color: var(--rf-text-muted);
  font-size: 12px;
}

.plot-rail__list {
  display: grid;
  align-content: start;
  gap: 4px;
  min-height: 0;
  margin: 0;
  padding: 0;
  overflow: auto;
  list-style: none;
}

.plot-rail__item {
  position: relative;
  display: grid;
  grid-template-columns: 10px 1fr auto;
  align-items: center;
  gap: 8px;
  width: 100%;
  padding: 7px 10px;
  border: 1px solid transparent;
  border-radius: var(--rf-radius);
  background: transparent;
  color: var(--rf-text);
  cursor: pointer;
  text-align: left;
}

.plot-rail__item:hover {
  background: var(--rf-bg-subtle);
}

.plot-rail__item.is-selected {
  border-color: var(--rf-primary-line);
  background: var(--rf-primary-soft);
}

.plot-rail__swatch {
  width: 10px;
  height: 26px;
  border-radius: 3px;
}

.plot-rail__main {
  display: grid;
  min-width: 0;
  line-height: 1.25;
}

.plot-rail__main strong {
  font-size: 14px;
}

.plot-rail__main small {
  overflow: hidden;
  color: var(--rf-text-muted);
  font-size: 12px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.plot-rail__value {
  font-size: 14px;
  font-variant-numeric: tabular-nums;
  font-weight: 650;
}

.plot-rail__value small {
  color: var(--rf-text-muted);
  font-weight: 500;
}

.plot-rail__dot {
  position: absolute;
  top: 4px;
  left: 4px;
  display: grid;
  min-width: 14px;
  height: 14px;
  place-items: center;
  padding: 0 3px;
  border-radius: 999px;
  color: #fff;
  font-size: 10px;
  font-weight: 700;
}
</style>
