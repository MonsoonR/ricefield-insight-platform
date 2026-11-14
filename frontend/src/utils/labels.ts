/** 界面上把内部编码换成中文的唯一入口（数据来源、来源类型）。 */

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

/** 批次号太长，界面只显示末尾日期等可读部分，完整值放悬停提示。 */
export function shortBatchId(value?: string | null): string {
  if (!value) return '--';
  const date = /(\d{8})$/.exec(value)?.[1];
  return date ? `${sourceLabel(value)} · ${date.slice(4, 6)}-${date.slice(6, 8)}` : value;
}
