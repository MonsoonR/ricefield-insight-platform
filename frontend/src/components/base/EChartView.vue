<template>
  <div class="echart-view-wrap">
    <div ref="chartRef" class="echart-view" :style="{ height: `${height}px` }" />
    <button
      v-if="saveName"
      type="button"
      class="echart-view__save no-print"
      :title="`保存图片：${saveName}`"
      aria-label="保存图表为图片"
      @click="saveImage"
    >
      <ImageDown :size="14" />
    </button>
  </div>
</template>

<script setup lang="ts">
import type { ECharts, EChartsOption } from 'echarts';
import { init } from 'echarts';
import { ImageDown } from 'lucide-vue-next';
import { onBeforeUnmount, onMounted, ref, watch } from 'vue';

import { buildExportFileName } from '@/services/reportExport';
import { CHART_THEME } from '@/utils/chartTheme';
import { downloadDataUrl, onPrintModeChange } from '@/utils/printReport';

const emit = defineEmits<{
  click: [params: unknown];
}>();

const props = withDefaults(
  defineProps<{
    option: EChartsOption;
    height?: number;
    /** 设置后在右上角显示"保存图片"按钮，值作为文件名的一部分（如"A02_田面水位_2025-07-22"）。 */
    saveName?: string;
  }>(),
  {
    height: 280,
    saveName: '',
  },
);

const chartRef = ref<HTMLDivElement>();
let chart: ECharts | undefined;
let resizeObserver: ResizeObserver | undefined;

function handleChartClick(params: unknown) {
  emit('click', params);
}

/** ECharts 自带导出：2 倍像素、白底 PNG。 */
function saveImage() {
  if (!chart) return;
  const url = chart.getDataURL({ type: 'png', pixelRatio: 2, backgroundColor: '#ffffff' });
  downloadDataUrl(url, buildExportFileName([props.saveName], 'png'));
}

onMounted(() => {
  if (!chartRef.value) {
    return;
  }
  chart = init(chartRef.value, CHART_THEME);
  chart.on('click', handleChartClick);
  chart.setOption(props.option, true);
  resizeObserver = new ResizeObserver(() => chart?.resize());
  resizeObserver.observe(chartRef.value);
  // 进入 / 退出打印模式时按新容器宽度同步重绘，避免打印时画布被拉伸放大。
  // 关闭过渡动画，保证打印截图前已经画完。
  unregisterPrintMode = onPrintModeChange(() => chart?.resize({ animation: { duration: 0 } }));
});

let unregisterPrintMode: (() => void) | undefined;

watch(
  () => props.option,
  (option) => {
    chart?.setOption(option, true);
  },
  { deep: true },
);

onBeforeUnmount(() => {
  resizeObserver?.disconnect();
  unregisterPrintMode?.();
  chart?.off('click', handleChartClick);
  chart?.dispose();
  chart = undefined;
});

defineExpose({ saveImage });
</script>

<style scoped>
.echart-view-wrap {
  position: relative;
  min-width: 0;
}

.echart-view {
  width: 100%;
  min-width: 0;
}

.echart-view__save {
  position: absolute;
  top: 0;
  right: 0;
  z-index: 2;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 24px;
  height: 24px;
  border: 1px solid var(--rf-border-soft);
  border-radius: 6px;
  background: rgba(255, 255, 255, 0.92);
  color: var(--rf-text-muted);
  cursor: pointer;
  opacity: 0;
  transition: opacity 0.15s ease;
}

.echart-view-wrap:hover .echart-view__save,
.echart-view__save:focus-visible {
  opacity: 1;
}

.echart-view__save:hover {
  border-color: var(--rf-primary);
  color: var(--rf-primary);
}

@media (hover: none) {
  .echart-view__save {
    opacity: 1;
  }
}

/* 打印兜底：若浏览器来不及按打印宽度重绘，至少不让画布超出容器。 */
@media print {
  .echart-view :deep(canvas) {
    max-width: 100%;
    height: auto !important;
  }
}
</style>
