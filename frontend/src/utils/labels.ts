/** 界面上把内部编码换成中文的唯一入口（数据来源、来源类型、采样频率、日聚合方式）。 */

const SOURCE_LABELS: Array<[string, string]> = [
  ['field-node', '模拟田间节点'],
  ['field_node', '模拟田间节点'],
  ['mock_sensor', '模拟田间节点'],
  ['weather', '模拟气象站'],
  ['survey', '模拟田间调查'],
  ['lab', '模拟土壤化验'],
  ['derived', '派生计算'],
];

/** 数据来源 / 来源类型的中文名；识别不了的模拟来源统一叫"模拟数据"，其余原样返回。 */
export function sourceLabel(value?: string | null): string {
  if (!value) return '--';
  const matched = SOURCE_LABELS.find(([key]) => value.includes(key));
  if (matched) return matched[1];
  if (value.includes('mock') || value.includes('simulated') || value.includes('demo')) return '模拟数据';
  return value;
}

/** 批次号太长，界面只显示批次日期（MM-DD），完整编号放悬停提示；来源另行显示，这里不重复。 */
export function shortBatchId(value?: string | null): string {
  if (!value) return '--';
  const date = /(\d{8})$/.exec(value)?.[1];
  return date ? `${date.slice(4, 6)}-${date.slice(6, 8)}` : value;
}

const FREQUENCY_LABELS: Record<string, string> = { '1h': '每小时', '1d': '每日', '5d': '每 5 天', season: '每季' };
const AGGREGATION_LABELS: Record<string, string> = { mean: '均值', sum: '合计', last: '末次值', max: '最大值', min: '最小值' };

/** 采样频率中文名（1h → 每小时、season → 每季）。 */
export function frequencyLabel(value?: string | null): string {
  if (!value) return '--';
  return FREQUENCY_LABELS[value] ?? value;
}

/** 日聚合方式中文名（mean → 均值）。 */
export function aggregationLabel(value?: string | null): string {
  if (!value) return '--';
  return AGGREGATION_LABELS[value] ?? value;
}