import assert from 'node:assert/strict';

const report = await import('../reportExport.ts');

// 文件名：去掉非法字符与空白，空片段跳过
assert.equal(report.sanitizeFileName(' A02 / 水位:趋势? '), 'A02_水位_趋势');
assert.equal(report.buildExportFileName(['驾驶舱报告', '2025-07-22']), '稻田智研_驾驶舱报告_2025-07-22');
assert.equal(report.buildExportFileName(['地块画像', null, 'A02', ''], 'png'), '稻田智研_地块画像_A02.png');
assert.equal(report.buildExportFileName(['多地块趋势 · 田面水位'], '.png'), '稻田智研_多地块趋势_·_田面水位.png');

// 数据模式：mock 与未知都标模拟，只有真实库标真实
assert.deepEqual(report.dataModeInfo('mock'), { label: 'Mock 模拟数据', simulated: true });
assert.equal(report.dataModeInfo(undefined).simulated, true);
assert.equal(report.dataModeInfo('demo').simulated, true);
assert.deepEqual(report.dataModeInfo('postgis'), { label: '真实传感器数据', simulated: false });

// 页眉字段
const rows = report.buildReportHeaderRows({
  reportName: '地块画像报告',
  scenarioName: '前郭灌区水稻演示场景',
  date: '2025-07-22',
  dataMode: 'mock',
  plotLabel: 'A02',
  generatedAt: new Date(2026, 10, 14, 9, 5),
});
assert.deepEqual(rows, [
  { label: '场景', value: '前郭灌区水稻演示场景' },
  { label: '数据日期', value: '2025-07-22' },
  { label: '地块', value: 'A02' },
  { label: '数据模式', value: 'Mock 模拟数据' },
  { label: '导出时间', value: '2026-11-14 09:05' },
]);
assert.equal(report.buildReportHeaderRows({ reportName: 'x', generatedAt: new Date(2026, 0, 1) }).length, 4);

console.log('reportExport service tests passed');
