/** 地图叠加层的纯函数：按相机计算的比例尺。 */

export interface ScaleBarSpec {
  width: number;
  meters: number;
  label: string;
}

const NICE_STEPS = [1, 2, 5];

/**
 * 根据"每像素对应多少米"选一个不超过 maxWidth 像素的整齐长度（1/2/5 × 10^n 米）。
 * 无法计算时返回 null，界面隐藏比例尺，不写死数值。
 */
export function niceScaleBar(metersPerPixel: number, maxWidth = 110): ScaleBarSpec | null {
  if (!Number.isFinite(metersPerPixel) || metersPerPixel <= 0 || maxWidth <= 0) {
    return null;
  }
  const maxMeters = metersPerPixel * maxWidth;
  const magnitude = 10 ** Math.floor(Math.log10(maxMeters));
  let meters = magnitude;
  for (const step of NICE_STEPS) {
    if (step * magnitude <= maxMeters) {
      meters = step * magnitude;
    }
  }
  const width = Math.round(meters / metersPerPixel);
  const label = meters >= 1000 ? `${meters / 1000} km` : `${meters} m`;
  return { width, meters, label };
}
