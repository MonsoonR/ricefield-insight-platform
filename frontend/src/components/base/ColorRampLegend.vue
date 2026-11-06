<template>
  <div class="ramp-legend" :class="{ 'ramp-legend--compact': compact }" role="img" :aria-label="ariaLabel">
    <div class="ramp-legend__head">
      <span class="ramp-legend__title">{{ title }}</span>
      <span v-if="unit" class="ramp-legend__unit">{{ unit }}</span>
    </div>
    <div class="ramp-legend__bar" :style="{ background: gradient }" />
    <div class="ramp-legend__ticks">
      <span v-for="tick in ticks" :key="tick.value" :style="{ left: `${tick.percent}%` }">{{ tick.label }}</span>
    </div>
    <div v-if="showNoData" class="ramp-legend__extra">
      <span class="ramp-legend__swatch" :style="{ background: noDataColor }" />无数据
      <span class="ramp-legend__swatch ramp-legend__swatch--dashed" />缺失 / 离线
      <span class="ramp-legend__swatch ramp-legend__swatch--alert" />异常读数
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue';

import { buildLegendGradient, buildLegendTicks } from '@/services/colorRamp';

const props = withDefaults(defineProps<{
  title: string;
  unit?: string | null;
  stops: Array<[number, string]>;
  noDataColor?: string;
  showNoData?: boolean;
  compact?: boolean;
  precision?: number;
}>(), {
  unit: null,
  noDataColor: '#CFD6D1',
  showNoData: true,
  compact: false,
  precision: 1,
});

const gradient = computed(() => buildLegendGradient(props.stops));
const ticks = computed(() => buildLegendTicks(props.stops, props.precision));
const ariaLabel = computed(() => {
  if (!props.stops.length) return `${props.title} 图例`;
  const first = props.stops[0][0];
  const last = props.stops[props.stops.length - 1][0];
  return `${props.title} 色阶图例，${first} 至 ${last}${props.unit ?? ''}`;
});
</script>

<style scoped>
.ramp-legend {
  display: grid;
  gap: 6px;
  min-width: 220px;
  padding: 10px 12px;
  border: 1px solid var(--rf-border-soft);
  border-radius: var(--rf-radius-lg);
  background: rgba(255, 255, 255, 0.94);
  box-shadow: var(--rf-shadow-overlay);
  color: var(--rf-text);
  font-size: 12px;
}

.ramp-legend--compact {
  min-width: 180px;
  padding: 8px 10px;
}

.ramp-legend__head {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  font-weight: 650;
}

.ramp-legend__unit {
  color: var(--rf-text-muted);
  font-weight: 500;
}

.ramp-legend__bar {
  height: 10px;
  border-radius: 999px;
  border: 1px solid rgba(20, 48, 36, 0.08);
}

.ramp-legend__ticks {
  position: relative;
  height: 14px;
  color: var(--rf-text-muted);
  font-variant-numeric: tabular-nums;
}

.ramp-legend__ticks span {
  position: absolute;
  top: 0;
  transform: translateX(-50%);
  white-space: nowrap;
}

.ramp-legend__ticks span:first-child {
  transform: none;
}

.ramp-legend__ticks span:last-child {
  transform: translateX(-100%);
}

.ramp-legend__extra {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px 10px;
  color: var(--rf-text-muted);
}

.ramp-legend__swatch {
  display: inline-block;
  width: 12px;
  height: 12px;
  margin-right: 4px;
  border-radius: 3px;
  vertical-align: -2px;
}

.ramp-legend__swatch--dashed {
  border: 1.5px dashed #6b7280;
}

.ramp-legend__swatch--alert {
  border: 2px solid var(--rf-status-warning);
}
</style>
