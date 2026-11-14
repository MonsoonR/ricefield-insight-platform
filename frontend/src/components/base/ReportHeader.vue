<template>
  <header class="report-header print-only">
    <div class="report-header__title">
      <strong>稻田智研平台 · {{ reportName }}</strong>
      <span v-if="mode.simulated" class="report-header__mock">模拟数据 · 非真实采集</span>
    </div>
    <dl class="report-header__rows">
      <div v-for="row in rows" :key="row.label">
        <dt>{{ row.label }}</dt>
        <dd>{{ row.value }}</dd>
      </div>
    </dl>
    <p class="report-header__note">
      提醒由可解释规则生成，阈值为演示默认值，只作提示，需结合田间实际确认。
    </p>
  </header>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue';

import { buildReportHeaderRows, dataModeInfo } from '@/services/reportExport';

const props = defineProps<{
  reportName: string;
  scenarioName?: string | null;
  date?: string | null;
  dataMode?: string | null;
  plotLabel?: string | null;
}>();

const generatedAt = ref(new Date());
const mode = computed(() => dataModeInfo(props.dataMode));
const rows = computed(() => buildReportHeaderRows({ ...props, generatedAt: generatedAt.value }));

function refreshTime() {
  generatedAt.value = new Date();
}

onMounted(() => window.addEventListener('beforeprint', refreshTime));
onBeforeUnmount(() => window.removeEventListener('beforeprint', refreshTime));
defineExpose({ refreshTime });
</script>

<style scoped>
.report-header {
  margin-bottom: 8px;
  padding-bottom: 6px;
  border-bottom: 2px solid var(--rf-primary-dark);
  color: var(--rf-text);
  font-size: 11px;
}

.report-header__title {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 12px;
}

.report-header__title strong {
  color: var(--rf-primary-dark);
  font-size: 16px;
}

.report-header__mock {
  padding: 1px 8px;
  border: 1px solid #b7791f;
  border-radius: 4px;
  color: #7a5a12;
  font-size: 11px;
  font-weight: 650;
}

.report-header__rows {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 18px;
  margin: 6px 0 0;
}

.report-header__rows div {
  display: flex;
  gap: 4px;
}

.report-header__rows dt {
  color: var(--rf-text-muted);
}

.report-header__rows dd {
  margin: 0;
  font-weight: 600;
}

.report-header__note {
  margin: 4px 0 0;
  color: var(--rf-text-muted);
}
</style>
