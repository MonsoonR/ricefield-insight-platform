<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue';

import { getApiErrorMessage } from '@/api';
import { fetchIrrigationScenarios } from '@/api/twin';
import { ChartCard, EChartView, ErrorState, PageContainer, SelectControl, StatCard } from '@/components/base';
import {
  STRATEGY_COLORS,
  awdPhaseAreas,
  buildBalanceOption,
  buildCumulativeOption,
  buildScenarioLevelOption,
  formatHours,
  plotRows,
  scenarioKpis,
  totalsOf,
} from '@/services/scenarioView';
import type { IrrigationScenarioResponse } from '@/types/api';

const threshold = ref(15);
const plotId = ref<string>();
const data = ref<IrrigationScenarioResponse>();
const loading = ref(false);
const error = ref('');
let requestSeq = 0;

const thresholdOptions = computed(() => data.value?.threshold_options ?? [10, 15, 20]);
const plotOptions = computed(() =>
  (data.value?.plots ?? []).map((plot) => ({ label: `${plot.plot_code} · ${plot.region ?? ''}`, value: plot.plot_id })));
const kpis = computed(() => scenarioKpis(data.value));
const levelOption = computed(() => buildScenarioLevelOption(data.value));
const cumulativeOption = computed(() => buildCumulativeOption(data.value));
const balanceOption = computed(() => buildBalanceOption(data.value));
const rows = computed(() => plotRows(data.value?.plots));
const phaseLegend = computed(() => {
  const seen = new Map<string, string>();
  for (const area of awdPhaseAreas(data.value)) if (!seen.has(area.code)) seen.set(area.code, area.name);
  return [...seen.entries()].map(([code, name]) => ({ code, name }));
});
const flooding = computed(() => totalsOf(data.value?.field, 'continuous_flooding'));
const awd = computed(() => totalsOf(data.value?.field, 'awd'));
const selectedCode = computed(() => data.value?.series.plot_code ?? '');

onMounted(load);
watch([threshold, plotId], () => void load());

async function load() {
  const seq = ++requestSeq;
  loading.value = true;
  error.value = '';
  try {
    const result = await fetchIrrigationScenarios({ plotId: plotId.value, awdThresholdCm: threshold.value });
    if (seq !== requestSeq) return;
    data.value = result;
    if (!plotId.value) plotId.value = result.series.plot_id;
  } catch (currentError) {
    if (seq === requestSeq) error.value = getApiErrorMessage(currentError, '情景推演数据加载失败。');
  } finally {
    if (seq === requestSeq) loading.value = false;
  }
}

function savingText(value: number | null) {
  return value === null ? '--' : `${value}%`;
}
</script>

<template>
  <PageContainer>
    <section class="scenario-toolbar panel">
      <div class="scenario-toolbar__group">
        <span>干湿交替落干深度</span>
        <div class="scenario-toggle" role="group" aria-label="干湿交替落干深度">
          <button
            v-for="option in thresholdOptions"
            :key="option"
            type="button"
            :class="{ 'is-active': threshold === option }"
            @click="threshold = option"
          >−{{ option }} cm</button>
        </div>
      </div>
      <label class="scenario-toolbar__plot">
        <span>水位过程地块</span>
        <SelectControl v-model="plotId" :options="plotOptions" :allow-empty="false" />
      </label>
      <p class="scenario-toolbar__hint">
        同一季模拟气象、同样的田块条件，只换水分管理方式；按理想执行推演，不计人为延迟。结果为模型推演，非实测，不估算产量。
      </p>
    </section>

    <ErrorState v-if="error" :message="error" compact />

    <section class="scenario-kpis">
      <StatCard v-for="item in kpis" :key="item.label" :label="item.label" :value="item.value" :note="item.note" :tone="item.tone" />
    </section>

    <div class="scenario-grid">
      <ChartCard
        :title="`田面水位过程 · ${selectedCode}`"
        description="逐时水位，倒挂柱为日降水。拖动下方滑块或按住 Ctrl 滚动鼠标可缩放时间。"
        :loading="loading && !data"
        :empty="!data"
      >
        <EChartView :option="levelOption" :height="340" />
        <ul class="scenario-legend" aria-label="阶段底色说明">
          <li>底色为干湿交替的管理阶段：</li>
          <li v-for="item in phaseLegend" :key="item.code"><i :class="`phase-${item.code}`" />{{ item.name }}</li>
        </ul>
      </ChartCard>

      <section class="scenario-rules panel">
        <h3 class="section-title">策略规则</h3>
        <article v-for="strategy in data?.strategies ?? []" :key="strategy.code" class="scenario-rule">
          <header><i :style="{ background: STRATEGY_COLORS[strategy.code] }" />{{ strategy.name }}</header>
          <ul><li v-for="rule in strategy.rules" :key="rule">{{ rule }}</li></ul>
        </article>
        <dl v-if="flooding && awd" class="scenario-rule__facts">
          <div><dt>田面无水层时长</dt><dd>淹灌 {{ formatHours(Math.round(flooding.no_standing_water_hours / 8)) }} · 干湿 {{ formatHours(Math.round(awd.no_standing_water_hours / 8)) }}（每块田平均）</dd></div>
        </dl>
      </section>

      <ChartCard
        title="全场累计灌水量"
        description="8 块田合计；阶梯上升处为一次灌水。"
        :loading="loading && !data"
        :empty="!data"
      >
        <EChartView :option="cumulativeOption" :height="260" />
      </ChartCard>

      <ChartCard
        title="全季水量平衡"
        description="全场按面积加权的水深（mm）。灌水 + 降水 = 蒸散 + 渗漏 + 排水 + 储水变化；干湿交替主要省在渗漏。"
        :loading="loading && !data"
        :empty="!data"
      >
        <EChartView :option="balanceOption" :height="260" />
      </ChartCard>
    </div>

    <section class="scenario-table panel">
      <h3 class="section-title">分地块结果 · 点击行查看该地块水位过程</h3>
      <div class="scenario-table__scroll">
        <table>
          <thead>
            <tr>
              <th>地块</th><th>区域</th><th class="num">面积</th>
              <th class="num">淹灌灌水</th><th class="num">淹灌次数</th>
              <th class="num">干湿灌水</th><th class="num">干湿次数</th>
              <th class="num">节水</th><th class="num">敏感期根层缺水</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="row in rows"
              :key="row.plotId"
              :class="{ 'is-active': row.plotId === plotId }"
              @click="plotId = row.plotId"
            >
              <td><strong>{{ row.plotCode }}</strong></td>
              <td>{{ row.region }}</td>
              <td class="num">{{ row.areaMu }} 亩</td>
              <td class="num">{{ row.floodingMm }} mm</td>
              <td class="num">{{ row.floodingCount }}</td>
              <td class="num">{{ row.awdMm }} mm</td>
              <td class="num">{{ row.awdCount }}</td>
              <td class="num is-saving">{{ savingText(row.savingPercent) }}</td>
              <td class="num" :class="{ 'is-risk': row.stressHours > 0 }">{{ row.stressHours ? `${row.stressHours} 小时` : '无' }}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <ul class="scenario-assumptions">
        <li v-for="item in data?.assumptions ?? []" :key="item">{{ item }}</li>
      </ul>
    </section>
  </PageContainer>
</template>

<style scoped>
.scenario-toolbar {
  display: grid;
  grid-template-columns: auto minmax(180px, 220px) 1fr;
  align-items: end;
  gap: 16px;
  margin-top: 16px;
  padding: 14px 16px;
}

.scenario-toolbar__group,
.scenario-toolbar__plot {
  display: grid;
  gap: 4px;
  color: var(--rf-text-muted);
  font-size: 12px;
}

.scenario-toolbar__hint {
  margin: 0;
  color: var(--rf-text-soft);
  font-size: 12px;
  line-height: 1.5;
}

.scenario-toggle {
  display: inline-flex;
  overflow: hidden;
  border: 1px solid var(--rf-border);
  border-radius: var(--rf-radius);
}

.scenario-toggle button {
  padding: 7px 14px;
  border: 0;
  background: var(--rf-surface);
  color: var(--rf-text-muted);
  cursor: pointer;
  font-size: 12px;
  font-variant-numeric: tabular-nums;
}

.scenario-toggle button + button {
  border-left: 1px solid var(--rf-border-soft);
}

.scenario-toggle button.is-active {
  background: var(--rf-primary-soft);
  color: var(--rf-primary);
  font-weight: 650;
}

.scenario-kpis {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
  margin-top: 16px;
}

.scenario-grid {
  display: grid;
  grid-template-columns: minmax(0, 2fr) minmax(280px, 1fr);
  gap: 16px;
  margin-top: 16px;
}

.scenario-legend {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 12px;
  margin: 6px 0 0;
  padding: 0;
  color: var(--rf-text-muted);
  font-size: 11px;
  list-style: none;
}

.scenario-legend li {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  white-space: nowrap;
}

.scenario-legend i {
  width: 12px;
  height: 10px;
  border: 1px solid var(--rf-border-soft);
  border-radius: 2px;
}

.phase-shallow { background: rgba(43, 127, 184, 0.18); }
.phase-mid_season_drying { background: rgba(201, 154, 46, 0.28); }
.phase-deep_water { background: rgba(142, 91, 181, 0.24); }
.phase-final_drainage { background: rgba(107, 112, 107, 0.2); }

.scenario-rules {
  display: grid;
  align-content: start;
  gap: 12px;
  padding: 16px;
}

.scenario-rule header {
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--rf-text);
  font-size: 14px;
  font-weight: 650;
}

.scenario-rule header i {
  width: 14px;
  height: 3px;
  border-radius: 2px;
}

.scenario-rule ul {
  display: grid;
  gap: 4px;
  margin: 6px 0 0;
  padding-left: 18px;
  color: var(--rf-text-muted);
  font-size: 12px;
  line-height: 1.55;
}

.scenario-rule__facts {
  margin: 0;
  padding-top: 10px;
  border-top: 1px solid var(--rf-border-soft);
  font-size: 12px;
}

.scenario-rule__facts dt {
  color: var(--rf-text-muted);
}

.scenario-rule__facts dd {
  margin: 2px 0 0;
}

.scenario-table {
  margin-top: 16px;
  padding: 16px;
}

.scenario-table__scroll {
  margin-top: 10px;
  overflow-x: auto;
}

.scenario-table table {
  width: 100%;
  min-width: 760px;
  border-collapse: collapse;
  font-size: 13px;
}

.scenario-table th,
.scenario-table td {
  padding: 9px 10px;
  border-bottom: 1px solid var(--rf-border-soft);
  text-align: left;
  white-space: nowrap;
}

.scenario-table th {
  color: var(--rf-text-muted);
  font-weight: 600;
}

.scenario-table .num {
  font-variant-numeric: tabular-nums;
  text-align: right;
}

.scenario-table tbody tr {
  cursor: pointer;
}

.scenario-table tbody tr:hover,
.scenario-table tbody tr.is-active {
  background: var(--rf-primary-soft);
}

.scenario-table .is-saving {
  color: var(--rf-primary);
  font-weight: 650;
}

.scenario-table .is-risk {
  color: #c0392b;
}

.scenario-assumptions {
  display: grid;
  gap: 4px;
  margin: 14px 0 0;
  padding-left: 18px;
  color: var(--rf-text-soft);
  font-size: 12px;
  line-height: 1.55;
}

@media (max-width: 1100px) {
  .scenario-toolbar,
  .scenario-grid {
    grid-template-columns: 1fr;
  }

  .scenario-kpis {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 560px) {
  .scenario-kpis {
    gap: 10px;
  }

  .scenario-kpis :deep(strong) {
    font-size: 20px;
  }
}
</style>
