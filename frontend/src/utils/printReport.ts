/**
 * 浏览器打印导出。
 *
 * 打印版式写在 `html.rf-print` 选择器下，而不是只写在 `@media print` 里：进入打印前先给根元素加上
 * 这个 class，页面在屏幕上按 A4 横向内容宽度（277 mm）排好版，图表此时就能按真实宽度同步重绘、
 * 地图同步截图；随后浏览器生成打印版式时宽度一致，不会出现图表被拉伸或字被放大。
 *
 * - "导出报告"按钮：printReport() → 进入打印模式 → 等异步准备（图片解码等）→ window.print() → 退出。
 * - 用户直接 Ctrl+P：beforeprint 同步进入打印模式，afterprint 退出（需先调用 installPrintMode）。
 */

export const PRINT_MODE_CLASS = 'rf-print';

type ModeListener = (active: boolean) => void;
type Preparer = () => void | Promise<void>;

const modeListeners = new Set<ModeListener>();
const preparers = new Set<Preparer>();
let active = false;
let printing = false;

/** 进入 / 退出打印模式时同步回调（图表重绘、地图截图）。 */
export function onPrintModeChange(listener: ModeListener): () => void {
  modeListeners.add(listener);
  return () => modeListeners.delete(listener);
}

/** 按钮导出时额外等待的异步准备（如等待地图快照解码）。 */
export function registerPrintPreparer(preparer: Preparer): () => void {
  preparers.add(preparer);
  return () => preparers.delete(preparer);
}

function notify(state: boolean) {
  modeListeners.forEach((listener) => {
    try {
      listener(state);
    } catch {
      // 单个组件失败不影响打印。
    }
  });
}

export function enterPrintMode(): void {
  if (active) return;
  active = true;
  document.documentElement.classList.add(PRINT_MODE_CLASS);
  void document.body.offsetHeight; // 强制同步排版，回调里读到的是打印宽度
  notify(true);
}

export function exitPrintMode(): void {
  if (!active) return;
  active = false;
  document.documentElement.classList.remove(PRINT_MODE_CLASS);
  void document.body.offsetHeight;
  notify(false);
}

let installed = false;

export function installPrintMode(): void {
  if (installed) return;
  installed = true;
  window.addEventListener('beforeprint', enterPrintMode);
  window.addEventListener('afterprint', () => {
    if (!printing) exitPrintMode();
  });
}

/** 等一帧；页面在后台时 requestAnimationFrame 会暂停，所以 100 ms 后无论如何继续。 */
const nextFrame = () => new Promise<void>((resolve) => {
  const timer = window.setTimeout(resolve, 100);
  window.requestAnimationFrame(() => {
    window.clearTimeout(timer);
    resolve();
  });
});

export async function printReport(fileName: string): Promise<void> {
  if (printing) return;
  printing = true;
  const originalTitle = document.title;
  try {
    enterPrintMode();
    await Promise.allSettled([...preparers].map((preparer) => preparer()));
    await nextFrame();
    await nextFrame();
    document.title = fileName; // 浏览器"另存为 PDF"的默认文件名
    window.print();
  } finally {
    document.title = originalTitle;
    printing = false;
    exitPrintMode();
  }
}

/** 触发浏览器下载一个 data URL。 */
export function downloadDataUrl(dataUrl: string, fileName: string): void {
  const link = document.createElement('a');
  link.href = dataUrl;
  link.download = fileName;
  document.body.appendChild(link);
  link.click();
  link.remove();
}
