/** 报告导出：文件名、数据模式标注、打印页眉字段。纯函数，不引用其它 service，不碰 DOM。 */

const ILLEGAL_FILE_CHARS = /[\\/:*?"<>|\s]+/g;

export function sanitizeFileName(text: string): string {
  return text.replace(ILLEGAL_FILE_CHARS, '_').replace(/_+/g, '_').replace(/^_|_$/g, '');
}

/** 例：buildExportFileName(['驾驶舱报告', '2025-07-22']) → "稻田智研_驾驶舱报告_2025-07-22"。 */
export function buildExportFileName(parts: Array<string | null | undefined>, extension = ''): string {
  const body = ['稻田智研', ...parts]
    .filter((part): part is string => Boolean(part && part.trim()))
    .map(sanitizeFileName)
    .filter(Boolean)
    .join('_');
  return extension ? `${body}.${extension.replace(/^\./, '')}` : body;
}

export interface DataModeInfo {
  label: string;
  simulated: boolean;
}

/** 未知模式按模拟处理：宁可多标"模拟"，也不能把模拟数据说成真实采集。 */
export function dataModeInfo(mode: string | null | undefined): DataModeInfo {
  if (mode === 'postgis' || mode === 'sensor') return { label: '真实传感器数据', simulated: false };
  return { label: mode === 'mock' || !mode ? 'Mock 模拟数据' : `${mode}（按模拟数据标注）`, simulated: true };
}

export interface ReportHeaderInput {
  reportName: string;
  scenarioName?: string | null;
  date?: string | null;
  dataMode?: string | null;
  plotLabel?: string | null;
  generatedAt: Date;
}

export interface ReportHeaderRow {
  label: string;
  value: string;
}

function pad(value: number): string {
  return String(value).padStart(2, '0');
}

export function formatGeneratedAt(value: Date): string {
  return `${value.getFullYear()}-${pad(value.getMonth() + 1)}-${pad(value.getDate())} ${pad(value.getHours())}:${pad(value.getMinutes())}`;
}

export function buildReportHeaderRows(input: ReportHeaderInput): ReportHeaderRow[] {
  const rows: ReportHeaderRow[] = [
    { label: '场景', value: input.scenarioName || '--' },
    { label: '数据日期', value: input.date || '--' },
  ];
  if (input.plotLabel) rows.push({ label: '地块', value: input.plotLabel });
  rows.push(
    { label: '数据模式', value: dataModeInfo(input.dataMode).label },
    { label: '导出时间', value: formatGeneratedAt(input.generatedAt) },
  );
  return rows;
}
