<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';

import { fetchCurrentScenario, fetchMetrics, getApiErrorMessage } from '@/api';
import { fetchDevices, fetchReminderRules } from '@/api/twin';
import { ErrorState, PageContainer } from '@/components/base';
import { usePlaybackStore } from '@/stores/playback';
import type { Device, Metric, ReminderRule, TwinScenario } from '@/types/api';
import { sourceLabel } from '@/utils/labels';
import { reminderCategoryLabel, reminderMeta } from '@/utils/status';

const playback = usePlaybackStore();
const scenario = ref<TwinScenario>();
const metrics = ref<Metric[]>([]);
const rules = ref<ReminderRule[]>([]);
const devices = ref<Device[]>([]);
const error = ref('');

const layers = [
  { name: '感知层', now: 'Mock 生成器模拟 8 个田间节点（水位、水温、土温、土壤含水率）+ 1 个气象站（气温、湿度、降水）', next: '团队自有传感器节点' },
  { name: '通信层', now: '进程内生成，无网络传输', next: 'MQTT 或 HTTP 上报（待确认），断线缓存补传' },
  { name: '数据层', now: '观测长表（小时）+ 日聚合，启动时生成并缓存', next: 'PostgreSQL + PostGIS 正式库' },
  { name: '孪生层', now: '日聚合、有效积温生育期估计、14 条规则智能提醒、质量检测', next: '同左，接入真实读数' },
  { name: '应用层', now: '驾驶舱、地图孪生、地块画像、指标对比、预警提醒、系统说明', next: '同左，可增设备管理页' },
];

const twins = [
  { name: '几何孪生', content: '田块边界、试验分区、设备点位', where: '地图（贴合田埂的 8 个地块、设备点）' },
  { name: '状态孪生', content: '水位、水温、土温、气温、湿度、降水、长势', where: '色阶地图、地块详情、趋势与对比' },
  { name: '过程孪生', content: '有效积温（基准 10 °C）推算生育期', where: '时间轴色带、画像生育进度图' },
  { name: '管理孪生', content: '智能提醒、阈值预警、历史回放', where: '预警提醒页、时间轴回放、地图高亮' },
];

const stages = [
  { code: 'A', name: 'Mock 数据', desc: '后端程序生成整季数据，地块性格可复现；全部标注模拟。', current: true },
  { code: 'B', name: '真实传感器', desc: '团队硬件上报进入同一套长表结构，Mock 与真实可切换。', current: false },
  { code: 'C', name: '图像 / 无人机（可选）', desc: '图像辅助确认生育期、计算长势，作为加分或论文拓展。', current: false },
];

const boundaries = [
  '不接入外部客户真实数据，不提供 Excel / GeoJSON / PDF / 图片导入中心',
  '只做智能提醒，不做自动控制执行（不自动开闸、不自动灌溉）',
  '不输出施肥量、用药等农艺处方，不做确定性病害诊断',
  '提醒阈值与农时为演示默认值，用于真实田块前需与导师或当地农技规范核对',
];

const docs = [
  ['docs/PROJECT_PLAN.md', '项目定位、孪生分层、数据阶段与范围'],
  ['docs/REALIGNMENT_2026-11.md', '2026-11 纠偏记录与已确认决定'],
  ['docs/ARCHITECTURE.md', '五层架构与前后端边界'],
  ['docs/DATA_MODEL.md', '场景、地块、设备、观测、生育期、农事、提醒模型'],
  ['docs/METRIC_DICTIONARY.md', '指标字典'],
  ['docs/IMPORT_GUIDE.md', 'Mock 数据生成规则与提醒规则'],
  ['docs/API.md', '接口契约'],
  ['docs/DESIGN_SYSTEM.md', '界面与交互规范'],
  ['docs/USER_MANUAL.md', '页面使用说明'],
  ['docs/DEMO_SCRIPT.md', '答辩演示脚本'],
];

const PRIORITY_LABEL: Record<string, string> = { core: '核心', auxiliary: '辅助', derived: '派生', secondary: '化验' };
const sortedMetrics = computed(() => {
  const order = ['core', 'auxiliary', 'derived', 'secondary'];
  return [...metrics.value].sort((a, b) => order.indexOf(a.priority ?? '') - order.indexOf(b.priority ?? ''));
});
const onlineCount = computed(() => devices.value.filter((device) => device.status === 'online').length);
const metricNames = computed(() => new Map(metrics.value.map((metric) => [metric.metric_code, metric.metric_name])));
const metricList = (codes: string[]) => codes.map((code) => metricNames.value.get(code) ?? code).join('、');
const deviceGroups = computed(() =>
  (['weather_station', 'field_node'] as const)
    .map((type) => {
      const items = devices.value.filter((device) => device.device_type === type);
      return {
        type,
        label: type === 'weather_station' ? '气象站' : '田间节点',
        items,
        metrics: metricList(items[0]?.metric_codes ?? []),
      };
    })
    .filter((group) => group.items.length),
);

onMounted(async () => {
  try {
    const [scenarioData, metricData, ruleData, deviceData] = await Promise.all([
      fetchCurrentScenario(),
      fetchMetrics(),
      fetchReminderRules(),
      fetchDevices(playback.currentDate || undefined),
    ]);
    scenario.value = scenarioData;
    metrics.value = metricData.items;
    rules.value = ruleData.items;
    devices.value = deviceData.items;
  } catch (currentError) {
    error.value = getApiErrorMessage(currentError, '系统说明数据加载失败。');
  }
});
</script>

<template>
  <PageContainer>
    <ErrorState v-if="error" :message="error" compact />

    <section class="docs-intro panel">
      <div>
        <h2>稻田智研平台 · 面向稻田水分管理与生育期识别的低成本数字孪生</h2>
        <p>
          主线：稻田环境感知 → 田块空间映射 → 状态趋势分析 → 生育期与水分智能提醒 → 可视化演示（含历史回放）。
          大学生创新训练项目兼本科毕业设计。
        </p>
      </div>
      <dl class="docs-intro__facts">
        <div><dt>数据模式</dt><dd><span class="docs-badge">{{ scenario?.data_mode === 'mock' ? 'Mock 模拟数据' : scenario?.data_mode ?? '--' }}</span></dd></div>
        <div><dt>作物</dt><dd>{{ scenario?.crop ?? '--' }}</dd></div>
        <div><dt>季节</dt><dd>{{ scenario?.date_range.start_date ?? '--' }} 至 {{ scenario?.date_range.end_date ?? '--' }}</dd></div>
        <div><dt>规模</dt><dd>{{ scenario?.plot_count ?? '--' }} 个地块 · {{ devices.length }} 台设备 · {{ scenario?.metric_count ?? '--' }} 个指标</dd></div>
      </dl>
    </section>

    <section class="docs-section panel">
      <header class="docs-arch__head">
        <h3 class="section-title">五层架构</h3>
        <span>数据自下而上流动；左为当前（阶段 A），右为接入真实传感器后（阶段 B）的变化</span>
      </header>
      <!-- 分层示意图：自上而下为应用层 → 感知层，层间箭头表示数据流向（自下而上）。 -->
      <ol class="docs-arch">
        <li v-for="(layer, index) in [...layers].reverse()" :key="layer.name" class="docs-arch__layer" :style="{ '--step': layers.length - 1 - index }">
          <strong class="docs-arch__name">{{ layer.name }}</strong>
          <span class="docs-arch__now">{{ layer.now }}</span>
          <span class="docs-arch__next"><em>阶段 B</em>{{ layer.next }}</span>
          <span v-if="index < layers.length - 1" class="docs-arch__arrow" aria-hidden="true">▲</span>
        </li>
      </ol>
    </section>

    <div class="docs-grid">
      <section class="docs-section panel">
        <h3 class="section-title">四层孪生</h3>
        <div class="docs-twins">
          <article v-for="twin in twins" :key="twin.name">
            <strong>{{ twin.name }}</strong>
            <p>{{ twin.content }}</p>
            <small>界面：{{ twin.where }}</small>
          </article>
        </div>
      </section>

      <section class="docs-section panel">
        <h3 class="section-title">数据阶段</h3>
        <ol class="docs-stages">
          <li v-for="stage in stages" :key="stage.code" :class="{ 'is-current': stage.current }">
            <span class="docs-stages__code">{{ stage.code }}</span>
            <div>
              <strong>{{ stage.name }}<em v-if="stage.current">当前</em></strong>
              <p>{{ stage.desc }}</p>
            </div>
          </li>
        </ol>
        <h4>边界</h4>
        <ul class="docs-boundaries">
          <li v-for="item in boundaries" :key="item">{{ item }}</li>
        </ul>
      </section>
    </div>

    <section class="docs-section panel">
      <h3 class="section-title">智能提醒规则（{{ rules.length }} 条）</h3>
      <div class="docs-table docs-table--rules">
        <table>
          <thead><tr><th>编码</th><th>类别</th><th>名称</th><th>触发条件</th><th>默认级别</th><th>依据</th></tr></thead>
          <tbody>
            <tr v-for="rule in rules" :key="rule.rule_code">
              <td><strong>{{ rule.rule_code }}</strong></td>
              <td>{{ reminderCategoryLabel[rule.category] }}</td>
              <td>{{ rule.name }}</td>
              <td>{{ rule.condition }}</td>
              <td><span :style="{ color: reminderMeta(rule.default_level).color }">{{ reminderMeta(rule.default_level).label }}</span></td>
              <td class="docs-table__muted">{{ rule.reference }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <div class="docs-grid">
      <section class="docs-section panel">
        <h3 class="section-title">指标字典（{{ metrics.length }} 个）</h3>
        <div class="docs-table">
          <table>
            <thead><tr><th>指标</th><th>层级</th><th>单位</th><th>频率</th><th>来源</th></tr></thead>
            <tbody>
              <tr v-for="metric in sortedMetrics" :key="metric.metric_code">
                <td>{{ metric.metric_name }} <small class="docs-table__muted">{{ metric.metric_code }}</small></td>
                <td>{{ PRIORITY_LABEL[metric.priority ?? ''] ?? '--' }}</td>
                <td>{{ metric.unit }}</td>
                <td>{{ metric.frequency }}</td>
                <td class="docs-table__muted nowrap">{{ sourceLabel(metric.source_type) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <section class="docs-section panel">
        <h3 class="section-title">设备清单（{{ onlineCount }}/{{ devices.length }} 在线{{ playback.currentDate ? ` · ${playback.currentDate}` : '' }}）</h3>
        <!-- 按设备类型分组：测量项每类只写一次，各设备只列状态与电量（U20）。 -->
        <div v-for="group in deviceGroups" :key="group.type" class="docs-devices">
          <p class="docs-devices__head">
            <strong>{{ group.label }} × {{ group.items.length }}</strong>
            <span>测量：{{ group.metrics }}</span>
          </p>
          <ul>
            <li v-for="device in group.items" :key="device.device_id" :class="{ 'is-offline': device.status !== 'online' }">
              <i aria-hidden="true" />
              <strong>{{ device.device_code }}</strong>
              <span>{{ device.status === 'online' ? '在线' : '离线' }}{{ device.battery_pct != null ? ` · ${device.battery_pct}%` : ' · 市电' }}</span>
            </li>
          </ul>
        </div>
        <h4>文档索引 <small>（项目仓库 docs/ 目录，答辩时可按需打开）</small></h4>
        <ul class="docs-index">
          <li v-for="[path, desc] in docs" :key="path"><code>{{ path }}</code><span>{{ desc }}</span></li>
        </ul>
      </section>
    </div>
  </PageContainer>
</template>

<style scoped>
.docs-intro {
  display: grid;
  grid-template-columns: minmax(0, 1.4fr) minmax(280px, 1fr);
  gap: 24px;
  margin-top: 16px;
  padding: 18px 20px;
}

.docs-intro h2 {
  margin: 0;
  color: var(--rf-primary-dark);
  font-size: 18px;
}

.docs-intro p {
  margin: 8px 0 0;
  color: var(--rf-text-muted);
  font-size: 14px;
  line-height: 1.7;
}

.docs-intro__facts {
  display: grid;
  gap: 8px;
  margin: 0;
  font-size: 13px;
}

.docs-intro__facts div {
  display: grid;
  grid-template-columns: 64px 1fr;
}

.docs-intro__facts dt {
  color: var(--rf-text-muted);
}

.docs-intro__facts dd {
  margin: 0;
}

.docs-badge {
  padding: 1px 8px;
  border: 1px solid var(--rf-rice-gold);
  border-radius: var(--rf-radius-tag);
  color: #7a5a12;
  font-size: 12px;
}

.docs-section {
  display: grid;
  align-content: start;
  gap: 12px;
  margin-top: 16px;
  padding: 16px 18px;
}

.docs-section h4 {
  margin: 6px 0 0;
  font-size: 13px;
}

.docs-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
}

.docs-arch__head {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 4px 12px;
}

.docs-arch__head span {
  color: var(--rf-text-muted);
  font-size: 12px;
}

/* 分层示意图：每层一条色带（自下而上颜色由浅绿到深绿），层间用箭头表示数据向上流动。 */
.docs-arch {
  display: grid;
  gap: 14px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.docs-arch__layer {
  position: relative;
  display: grid;
  grid-template-columns: 96px minmax(0, 1.4fr) minmax(0, 1fr);
  align-items: stretch;
  overflow: visible;
  border: 1px solid var(--rf-border-soft);
  border-radius: var(--rf-radius-lg);
  background: var(--rf-surface);
  font-size: 13px;
}

.docs-arch__name {
  display: grid;
  place-items: center;
  border-radius: calc(var(--rf-radius-lg) - 1px) 0 0 calc(var(--rf-radius-lg) - 1px);
  background: color-mix(in srgb, var(--rf-primary) calc(18% + var(--step) * 16%), white);
  color: color-mix(in srgb, var(--rf-primary-dark) calc(70% + var(--step) * 6%), white);
  font-size: 14px;
}

.docs-arch__layer:nth-child(-n + 2) .docs-arch__name {
  color: #fff;
}

.docs-arch__now {
  padding: 10px 14px;
  line-height: 1.6;
}

.docs-arch__next {
  padding: 10px 14px;
  border-left: 1px dashed var(--rf-border);
  color: var(--rf-text-muted);
  line-height: 1.6;
}

.docs-arch__next em {
  margin-right: 6px;
  padding: 0 6px;
  border-radius: var(--rf-radius-tag);
  background: var(--rf-bg-subtle);
  color: var(--rf-text-muted);
  font-size: 11px;
  font-style: normal;
}

.docs-arch__arrow {
  position: absolute;
  bottom: -15px;
  left: 40px;
  color: var(--rf-primary);
  font-size: 10px;
  line-height: 1;
}

.docs-devices {
  display: grid;
  gap: 6px;
}

.docs-devices__head {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 12px;
  margin: 0;
  font-size: 13px;
}

.docs-devices__head span {
  color: var(--rf-text-muted);
  font-size: 12px;
}

.docs-devices ul {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
  gap: 6px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.docs-devices li {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 8px;
  border: 1px solid var(--rf-border-soft);
  border-radius: var(--rf-radius);
  font-size: 12px;
}

.docs-devices li i {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--rf-status-normal);
}

.docs-devices li.is-offline i {
  background: var(--rf-status-empty);
}

.docs-devices li span {
  color: var(--rf-text-muted);
}

.docs-section h4 small {
  color: var(--rf-text-soft);
  font-weight: 400;
}

/* 规则表：名称与类别不折行。 */
.docs-table td:nth-child(2),
.docs-table td:nth-child(3) {
  white-space: nowrap;
}

.docs-twins {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}

.docs-twins article {
  padding: 10px 12px;
  border: 1px solid var(--rf-border-soft);
  border-radius: var(--rf-radius);
}

.docs-twins strong {
  color: var(--rf-primary-dark);
  font-size: 14px;
}

.docs-twins p {
  margin: 4px 0;
  font-size: 13px;
}

.docs-twins small {
  color: var(--rf-text-muted);
  font-size: 12px;
}

.docs-stages {
  display: grid;
  gap: 8px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.docs-stages li {
  display: grid;
  grid-template-columns: 30px 1fr;
  gap: 10px;
  color: var(--rf-text-muted);
  font-size: 13px;
}

.docs-stages li.is-current {
  color: var(--rf-text);
}

.docs-stages__code {
  display: grid;
  width: 28px;
  height: 28px;
  place-items: center;
  border-radius: 50%;
  background: var(--rf-bg-subtle);
  font-weight: 700;
}

.docs-stages li.is-current .docs-stages__code {
  background: var(--rf-primary);
  color: #fff;
}

.docs-stages strong em {
  margin-left: 6px;
  padding: 0 6px;
  border-radius: var(--rf-radius-tag);
  background: var(--rf-primary-soft);
  color: var(--rf-primary);
  font-size: 11px;
  font-style: normal;
}

.docs-stages p {
  margin: 2px 0 0;
}

.docs-boundaries {
  display: grid;
  gap: 4px;
  margin: 0;
  padding-left: 18px;
  color: var(--rf-text-muted);
  font-size: 13px;
}

.docs-table {
  overflow-x: auto;
}

.docs-table table {
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
}

.docs-table th,
.docs-table td {
  padding: 7px 10px;
  border-bottom: 1px solid var(--rf-border-soft);
  text-align: left;
  vertical-align: top;
}

.docs-table th {
  color: var(--rf-text-muted);
  font-weight: 600;
  white-space: nowrap;
}

.docs-table .nowrap,
.docs-table td:first-child {
  white-space: nowrap;
}

.docs-table__muted {
  color: var(--rf-text-muted);
  font-size: 12px;
}

.is-online {
  color: var(--rf-status-normal);
}

.is-offline {
  color: var(--rf-status-empty);
}

.docs-index {
  display: grid;
  gap: 4px;
  margin: 0;
  padding: 0;
  list-style: none;
  font-size: 12px;
}

.docs-index li {
  display: grid;
  grid-template-columns: 220px 1fr;
  gap: 8px;
}

.docs-index code {
  color: var(--rf-primary);
}

.docs-index span {
  color: var(--rf-text-muted);
}

@media (max-width: 1100px) {
  .docs-intro,
  .docs-grid,
  .docs-twins {
    grid-template-columns: 1fr;
  }

  .docs-arch__layer {
    grid-template-columns: 72px minmax(0, 1fr);
  }

  .docs-arch__next {
    grid-column: 2;
    border-top: 1px dashed var(--rf-border);
    border-left: 0;
  }

  .docs-arch__name {
    grid-row: span 2;
  }

  .docs-index li {
    grid-template-columns: 1fr;
  }

  /* 规则表在窄屏保持可读宽度，在自身容器内横向滚动，不压缩"触发条件"列。 */
  .docs-table--rules table {
    min-width: 760px;
  }
}
</style>
