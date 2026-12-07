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
          :class="{ 'is-selected': item.plot_id === selectedPlotId, 'is-hovered': hoverPlotId && item.plot_id === hoverPlotId }"
          :aria-pressed="item.plot_id === selectedPlotId"
          @click="emit('select', item.plot_id ?? '')"
          @mouseenter="emit('hover', item.plot_id ?? '')"
          @mouseleave="emit('hover', '')"
          @focus="emit('hover', item.plot_id ?? '')"
          @blur="emit('hover', '')"
        >
          <span class="plot-rail__swatch" :style="{ background: item.fill_color ?? '#CFD6D1' }" />
          <span class="plot-rail__main">
            <strong>{{ item.plot_code }}</strong>
            <!-- 水位图层显示相对目标的状态；其他指标显示生育期（U19）。 -->
            <small v-if="targetStatus(item)" :class="`is-${targetStatus(item)?.tone}`">{{ targetStatus(item)?.text }}</small>
            <small v-else>{{ item.stage_name ?? '--' }}</small>
          </span>
          <span class="plot-rail__value">
            {{ formatValue(item.value) }}<small v-if="hasValue(item.value)"> {{ unit }}</small>
          </span>
          <span
            v-if="item.open_reminder_count"
            class="plot-rail__dot"
            :style="{ background: reminderMeta(item.max_reminder_level).color }"
            :title="`当日 ${item.open_reminder_count} 条地块提醒（含当天已解除）`"
          >{{ item.open_reminder_count }}</span>
        </button>
      </li>
    </ul>
  </section>
</template>

<script setup lang="ts">
import { targetStatus, type MapFeatureProperties } from '@/services/mapAnalysis';
import { reminderMeta } from '@/utils/status';

defineProps<{
  items: MapFeatureProperties[];
  selectedPlotId?: string;
  /** 地图上悬停的地块，列表同步高亮。 */
  hoverPlotId?: string;
  metricName: string;
  unit?: string | null;
}>();

const emit = defineEmits<{ select: [plotId: string]; hover: [plotId: string] }>();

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

.plot-rail__item:hover,
.plot-rail__item.is-hovered {
  background: var(--rf-bg);
}

/* 回放时色块和数值平滑过渡（改进思路 G），尊重"减少动态效果"设置（全局已处理）。 */
.plot-rail__swatch {
  transition: background-color 0.45s ease;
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

.plot-rail__main small.is-low {
  color: #8a6a3f;
  font-weight: 650;
}

.plot-rail__main small.is-high {
  color: var(--rf-water);
  font-weight: 650;
}

.plot-rail__main small.is-ok {
  color: var(--rf-text-soft);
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
