/**
 * 全站 ECharts 主题（改进思路 D）：统一字体、坐标轴、网格线、提示框和图例。
 * 各图表只写数据语义相关的颜色（水 = 蓝、目标带、阈值线等），通用外观由主题负责。
 */
import { registerTheme } from 'echarts';

export const CHART_THEME = 'ricefield';

const TEXT = '#252b27';
const MUTED = '#6b706b';
const LINE = '#dedcd5';
const SPLIT = '#ecebe6';
const FONT = 'ui-sans-serif, system-ui, -apple-system, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif';

const axis = {
  axisLine: { show: true, lineStyle: { color: LINE } },
  axisTick: { show: false },
  axisLabel: { color: MUTED, fontSize: 11 },
  splitLine: { show: true, lineStyle: { color: SPLIT } },
  nameTextStyle: { color: MUTED, fontSize: 11 },
};

registerTheme(CHART_THEME, {
  color: ['#2B7FB8', '#D9622B', '#2E8B57', '#8E5BB5', '#C99A2E', '#17A2B8', '#C0392B', '#6B7280'],
  backgroundColor: 'transparent',
  textStyle: { fontFamily: FONT, color: TEXT },
  categoryAxis: { ...axis, splitLine: { show: false } },
  valueAxis: { ...axis, axisLine: { show: false } },
  legend: { textStyle: { color: MUTED, fontSize: 11 }, itemWidth: 12, itemHeight: 8 },
  tooltip: {
    backgroundColor: 'rgba(255, 255, 255, 0.97)',
    borderColor: LINE,
    borderWidth: 1,
    padding: [6, 10],
    textStyle: { color: TEXT, fontSize: 12 },
    extraCssText: 'box-shadow: 0 6px 18px rgba(32, 30, 24, 0.12); border-radius: 8px;',
  },
  line: { symbolSize: 4, smooth: false, lineStyle: { width: 2 } },
  bar: { itemStyle: { borderRadius: [3, 3, 0, 0] } },
  markLine: { label: { color: MUTED, fontSize: 10 } },
});
