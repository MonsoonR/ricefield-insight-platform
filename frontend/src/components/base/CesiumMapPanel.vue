<template>
  <section class="map-panel">
    <header v-if="title || $slots.toolbar" class="map-panel__header">
      <div>
        <h2>{{ title }}</h2>
        <p>{{ featureCount }} 个地块 · 卫星底图 + 地块指标图层</p>
      </div>
      <slot name="toolbar" />
    </header>
    <div class="map-panel__canvas" :style="canvasStyle">
      <div ref="containerRef" class="map-panel__cesium" />
      <!-- 打印时用画布快照代替 WebGL 画布（WebGL 不保留绘制缓冲，直接打印可能是空白或被拉伸）。 -->
      <img ref="snapshotRef" class="map-panel__snapshot" alt="地图快照">
      <div v-if="$slots.filters" class="map-panel__filters no-print">
        <slot name="filters" />
      </div>
      <div class="map-panel__tools map-panel__tools--left no-print">
        <button type="button" title="定位选中地块" aria-label="定位选中地块" @click="locateSelectedPlot">
          <AimOutlined />
        </button>
        <button
          type="button"
          title="图层"
          aria-label="图层开关"
          :aria-expanded="layerPanelOpen"
          :class="{ 'is-active': layerPanelOpen }"
          @click="layerPanelOpen = !layerPanelOpen"
        >
          <AppstoreOutlined />
        </button>
        <button type="button" title="回到默认视角" aria-label="回到默认视角" @click="zoomHome">
          <HomeOutlined />
        </button>
      </div>
      <div v-if="layerPanelOpen" class="map-panel__layers no-print" role="group" aria-label="图层开关">
        <label v-for="item in layerOptions" :key="item.key">
          <input v-model="layerState[item.key]" type="checkbox">
          <span>{{ item.label }}</span>
        </label>
      </div>
      <div class="map-panel__tools map-panel__tools--right no-print">
        <button type="button" title="放大" @click="zoomIn">
          <PlusOutlined />
        </button>
        <button type="button" title="缩小" @click="zoomOut">
          <MinusOutlined />
        </button>
      </div>
      <div v-if="imageryError" class="map-panel__notice map-panel__notice--error">
        {{ imageryError }}
      </div>
      <div v-else-if="loading" class="map-panel__notice">正在加载地图图层...</div>
      <div v-if="empty" class="map-panel__empty">暂无可展示地块</div>
      <div v-if="$slots.legend" class="map-panel__legend">
        <slot name="legend" />
      </div>
      <div v-else-if="legend?.color_stops?.length" class="map-panel__legend">
        <ColorRampLegend
          :title="legendTitle || '当前指标'"
          :unit="legend.unit"
          :stops="legend.color_stops"
          :no-data-color="legend.no_data_color"
          compact
        />
      </div>
      <div v-if="scaleBar && layerState.scale" class="map-panel__scale" aria-hidden="true">
        <span class="map-panel__scale-bar" :style="{ width: `${scaleBar.width}px` }" />
        <span>{{ scaleBar.label }}</span>
      </div>
    </div>
  </section>
</template>

<script setup lang="ts">
import {
  Crosshair as AimOutlined,
  Home as HomeOutlined,
  Layers as AppstoreOutlined,
  Minus as MinusOutlined,
  Plus as PlusOutlined,
} from 'lucide-vue-next';
import {
  BoundingSphere,
  CallbackProperty,
  Cartographic,
  Cartesian2,
  Cartesian3,
  Color,
  ColorMaterialProperty,
  ConstantProperty,
  GeoJsonDataSource,
  HeadingPitchRange,
  HorizontalOrigin,
  Ion,
  IonWorldImageryStyle,
  LabelStyle,
  Math as CesiumMath,
  PolylineDashMaterialProperty,
  ScreenSpaceEventHandler,
  ScreenSpaceEventType,
  UrlTemplateImageryProvider,
  VerticalOrigin,
  Viewer,
  createWorldImageryAsync,
  type Entity,
} from 'cesium';
import 'cesium/Build/Cesium/Widgets/widgets.css';
import { computed, onBeforeUnmount, onMounted, reactive, ref, shallowRef, watch } from 'vue';

import ColorRampLegend from '@/components/base/ColorRampLegend.vue';
import { onPrintModeChange, registerPrintPreparer } from '@/utils/printReport';
import {
  resolvePlotVisualStatus,
  resolvePlotVisualStyle,
  type MapFeatureCollection,
  type MapFeatureProperties,
} from '@/services/mapAnalysis';
import { collectLonLatPoints, niceScaleBar, type ScaleBarSpec } from '@/services/mapOverlays';
import type { Device, MapLegend } from '@/types/api';
import { reminderMeta } from '@/utils/status';

const props = withDefaults(
  defineProps<{
    title?: string;
    height?: number;
    featureCollection: MapFeatureCollection;
    loading?: boolean;
    selectedPlotId?: string;
    /** 外部（如地块列表）悬停的地块，地图上加一圈浅色描边（改进思路 G）。 */
    hoverPlotId?: string;
    /** 被外部浮层遮住的边距（px）：地图工具、图例、比例尺让开浮层，取景把地块放进可见区域（沉浸布局用）。 */
    framePadding?: { top?: number; right?: number; bottom?: number; left?: number } | null;
    showBoundaries?: boolean;
    showMetricLayer?: boolean;
    showWarnings?: boolean;
    showRegionBoundary?: boolean;
    tightView?: boolean;
    devices?: Device[];
    legend?: MapLegend | null;
    legendTitle?: string;
    valueUnit?: string | null;
  }>(),
  {
    title: '',
    height: 520,
    loading: false,
    selectedPlotId: undefined,
    hoverPlotId: undefined,
    framePadding: null,
    showBoundaries: true,
    showMetricLayer: true,
    showWarnings: true,
    showRegionBoundary: false,
    tightView: false,
    devices: () => [],
    legend: null,
    legendTitle: '',
    valueUnit: null,
  },
);

const emit = defineEmits<{
  'plot-click': [properties: MapFeatureProperties];
  'plot-hover': [plotId: string];
  'imagery-error': [message: string];
}>();

const containerRef = ref<HTMLDivElement>();
const snapshotRef = ref<HTMLImageElement>();
const viewer = shallowRef<Viewer>();
let unregisterPrintPreparer: (() => void) | undefined;
let unregisterPrintMode: (() => void) | undefined;
let hoverFrameId = 0;
let pendingHoverPosition: Cartesian2 | undefined;
let lastHoverPlotId = '';
const dataSource = shallowRef<GeoJsonDataSource>();
const imageryError = ref('');
const polygonAlpha = computed(() => (layerState.translucent ? 0.6 : 1));
const outlineEntities: Entity[] = [];
const labelEntities: Entity[] = [];
const regionBoundaryEntities: Entity[] = [];
const deviceEntities: Entity[] = [];
let clickHandler: ScreenSpaceEventHandler | undefined;
let renderRequestId = 0;
let resizeObserver: ResizeObserver | undefined;
let resizeFrameId = 0;
let removeCameraListener: (() => void) | undefined;

type LayerKey = 'boundaries' | 'metric' | 'devices' | 'reminders' | 'regions' | 'scale' | 'translucent';
const layerPanelOpen = ref(false);
const layerState = reactive<Record<LayerKey, boolean>>({
  boundaries: true,
  metric: true,
  devices: true,
  reminders: true,
  regions: false,
  scale: true,
  translucent: false,
});
const layerOptions: Array<{ key: LayerKey; label: string }> = [
  { key: 'boundaries', label: '地块边界' },
  { key: 'metric', label: '指标着色' },
  { key: 'devices', label: '设备点位' },
  { key: 'reminders', label: '提醒高亮' },
  { key: 'regions', label: '区域边界' },
  { key: 'scale', label: '比例尺' },
  { key: 'translucent', label: '半透明' },
];
const scaleBar = ref<ScaleBarSpec | null>(null);

const showBoundaryLayer = computed(() => props.showBoundaries && layerState.boundaries);
const showMetricColor = computed(() => props.showMetricLayer && layerState.metric);
const showReminderLayer = computed(() => props.showWarnings && layerState.reminders);
const showRegionLayer = computed(() => props.showRegionBoundary || layerState.regions);

const featureCount = computed(() => props.featureCollection.features.length);
const padding = computed(() => ({
  top: props.framePadding?.top ?? 0,
  right: props.framePadding?.right ?? 0,
  bottom: props.framePadding?.bottom ?? 0,
  left: props.framePadding?.left ?? 0,
}));
const canvasStyle = computed(() => ({
  height: `${props.height}px`,
  minHeight: `${props.height}px`,
  '--rf-map-pad-top': `${padding.value.top}px`,
  '--rf-map-pad-right': `${padding.value.right}px`,
  '--rf-map-pad-bottom': `${padding.value.bottom}px`,
  '--rf-map-pad-left': `${padding.value.left}px`,
}));
const empty = computed(() => !props.loading && featureCount.value === 0);

onMounted(async () => {
  if (!containerRef.value) {
    return;
  }

  const token = import.meta.env.VITE_CESIUM_ION_TOKEN as string | undefined;
  if (token) {
    Ion.defaultAccessToken = token;
  }

  viewer.value = new Viewer(containerRef.value, {
    animation: false,
    baseLayer: false,
    baseLayerPicker: false,
    fullscreenButton: false,
    geocoder: false,
    homeButton: false,
    infoBox: false,
    navigationHelpButton: false,
    sceneModePicker: false,
    selectionIndicator: false,
    skyAtmosphere: false,
    skyBox: false,
    timeline: false,
  });

  // 底图失败时显示浅色兜底，而不是黑屏 / 深色。
  viewer.value.scene.globe.baseColor = Color.fromCssColorString('#E4E3DD');
  viewer.value.scene.backgroundColor = Color.fromCssColorString('#EFEEE9');
  viewer.value.scene.screenSpaceCameraController.enableTilt = false;
  viewer.value.scene.screenSpaceCameraController.enableRotate = true;
  viewer.value.camera.percentageChanged = 0.05;
  removeCameraListener = viewer.value.camera.changed.addEventListener(updateScaleBar);
  resizeObserver = new ResizeObserver(() => {
    scheduleViewerResize();
  });
  resizeObserver.observe(containerRef.value);
  document.addEventListener('visibilitychange', handleVisibilityChange);
  unregisterPrintMode = onPrintModeChange((active) => {
    const padded = padding.value.top + padding.value.right + padding.value.bottom + padding.value.left > 0;
    if (active) {
      // 有浮层边距（沉浸布局）时，先按打印版式的无边距重新取景再截图。
      if (padded) frameFeatures(true, true);
      captureSnapshot();
    } else if (padded) {
      frameFeatures(true);
    }
  });
  unregisterPrintPreparer = registerPrintPreparer(prepareSnapshot);

  await setupImageryLayer();
  scheduleViewerResize();

  clickHandler = new ScreenSpaceEventHandler(viewer.value.scene.canvas);
  clickHandler.setInputAction((movement: ScreenSpaceEventHandler.PositionedEvent) => {
    selectFeatureAtPosition(movement.position);
  }, ScreenSpaceEventType.LEFT_CLICK);
  // 悬停联动（改进思路 G）：鼠标移过地块时通知外部，用几何判断代替逐帧 drillPick，开销小。
  clickHandler.setInputAction((movement: ScreenSpaceEventHandler.MotionEvent) => {
    pendingHoverPosition = movement.endPosition;
    if (!hoverFrameId) {
      hoverFrameId = window.requestAnimationFrame(() => {
        hoverFrameId = 0;
        if (!pendingHoverPosition) return;
        const plotId = getFeaturePropertiesAtPosition(pendingHoverPosition)?.plot_id ?? '';
        if (plotId !== lastHoverPlotId) {
          lastHoverPlotId = plotId;
          emit('plot-hover', plotId);
          if (viewer.value && !viewer.value.isDestroyed()) {
            viewer.value.scene.canvas.style.cursor = plotId ? 'pointer' : '';
          }
        }
      });
    }
  }, ScreenSpaceEventType.MOUSE_MOVE);

  void renderGeoJson();
});

onBeforeUnmount(() => {
  renderRequestId += 1;
  document.removeEventListener('visibilitychange', handleVisibilityChange);
  unregisterPrintMode?.();
  unregisterPrintPreparer?.();
  removeCameraListener?.();
  removeCameraListener = undefined;
  clearDevices();
  resizeObserver?.disconnect();
  resizeObserver = undefined;
  if (resizeFrameId) {
    window.cancelAnimationFrame(resizeFrameId);
    resizeFrameId = 0;
  }
  if (hoverFrameId) {
    window.cancelAnimationFrame(hoverFrameId);
    hoverFrameId = 0;
  }
  clearDataSource();
  clickHandler?.destroy();
  if (viewer.value && !viewer.value.isDestroyed()) {
    viewer.value.destroy();
  }
  viewer.value = undefined;
});

watch(
  () => props.featureCollection,
  () => {
    void renderGeoJson();
  },
);

watch(
  () => props.height,
  () => {
    scheduleViewerResize();
  },
);

// 布局切换（浮层边距或容器高度变化）后，等两帧让容器与画布尺寸都更新，再按新尺寸重新取景。
let reframeFrameId = 0;
watch(
  () => [padding.value.top, padding.value.right, padding.value.bottom, padding.value.left, props.height],
  (next, previous) => {
    const paddingChanged = next.slice(0, 4).join() !== previous.slice(0, 4).join();
    const hasPadding = next.slice(0, 4).some((value) => value > 0);
    // 只有高度变化且没有浮层时不重新取景，保留用户拖动后的视角。
    if (!paddingChanged && !hasPadding) return;
    if (reframeFrameId) window.cancelAnimationFrame(reframeFrameId);
    reframeFrameId = window.requestAnimationFrame(() => {
      reframeFrameId = window.requestAnimationFrame(() => {
        reframeFrameId = 0;
        if (!viewer.value || viewer.value.isDestroyed()) return;
        viewer.value.resize();
        frameFeatures(true);
      });
    });
  },
);

// 悬停只重画描边，不重算填充。
watch(
  () => props.hoverPlotId,
  () => {
    renderOutlines();
  },
);

watch(
  () => [
    props.selectedPlotId,
    showBoundaryLayer.value,
    showMetricColor.value,
    showReminderLayer.value,
    showRegionLayer.value,
    polygonAlpha.value,
  ],
  () => {
    applyEntityStyles();
    renderMapOverlays();
  },
);

watch(
  () => [props.devices, layerState.devices],
  () => {
    renderDevices();
  },
  { deep: true },
);

/** 先渲染一帧再立即读像素，绘制缓冲在同一任务内仍有效。 */
function captureSnapshot() {
  const currentViewer = viewer.value;
  const image = snapshotRef.value;
  if (!currentViewer || currentViewer.isDestroyed() || !image) return;
  try {
    // 按打印版式下的容器尺寸同步调整画布，再渲染一帧。
    currentViewer.resize();
    currentViewer.scene.render();
    image.src = currentViewer.scene.canvas.toDataURL('image/png');
  } catch {
    // 底图跨域等原因导致无法读取时，保留 WebGL 画布直接打印。
    image.removeAttribute('src');
  }
}

/** "导出报告"按钮走这里：截图后等图片解码完再打印，避免打印出空白。 */
async function prepareSnapshot() {
  captureSnapshot();
  await snapshotRef.value?.decode?.().catch(() => undefined);
}

function handleVisibilityChange() {
  if (document.visibilityState === 'visible') {
    scheduleViewerResize();
    viewer.value?.scene.requestRender();
  }
}

function updateScaleBar() {
  const currentViewer = viewer.value;
  if (!currentViewer || currentViewer.isDestroyed()) {
    scaleBar.value = null;
    return;
  }
  const canvas = currentViewer.scene.canvas;
  const y = canvas.clientHeight - 30;
  const x = canvas.clientWidth - 140;
  const ellipsoid = currentViewer.scene.globe.ellipsoid;
  const left = currentViewer.camera.pickEllipsoid(new Cartesian2(x, y), ellipsoid);
  const right = currentViewer.camera.pickEllipsoid(new Cartesian2(x + 100, y), ellipsoid);
  if (!left || !right) {
    scaleBar.value = null;
    return;
  }
  scaleBar.value = niceScaleBar(Cartesian3.distance(left, right) / 100, 110);
}

async function setupImageryLayer() {
  if (!viewer.value || viewer.value.isDestroyed()) {
    return;
  }

  try {
    const token = import.meta.env.VITE_CESIUM_ION_TOKEN as string | undefined;
    const fallbackUrl = import.meta.env.VITE_CESIUM_IMAGERY_URL as string | undefined;
    const publicSatelliteUrl = 'https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}';
    const provider = fallbackUrl
      ? new UrlTemplateImageryProvider({ url: fallbackUrl, enablePickFeatures: false })
      : token
        ? await createWorldImageryAsync({ style: IonWorldImageryStyle.AERIAL })
        : new UrlTemplateImageryProvider({ url: publicSatelliteUrl, enablePickFeatures: false });

    viewer.value.imageryLayers.removeAll();
    const imagery = viewer.value.imageryLayers.addImageryProvider(provider);
    // 底图降饱和、提亮（改进思路 F 轻量版）：让卫星图退到背景，地块色阶更突出，也不再像浅色页面上的一个深色洞。
    imagery.saturation = 0.35;
    imagery.brightness = 1.4;
    imagery.contrast = 0.85;
    imageryError.value = '';
  } catch (error) {
    const message = error instanceof Error ? error.message : String(error);
    imageryError.value = `卫星底图加载失败，请检查 VITE_CESIUM_ION_TOKEN 或 VITE_CESIUM_IMAGERY_URL 配置。（${message}）`;
    emit('imagery-error', imageryError.value);
  }
}

async function renderGeoJson() {
  const currentViewer = viewer.value;
  if (!currentViewer || currentViewer.isDestroyed()) {
    return;
  }
  const requestId = ++renderRequestId;

  clearDataSource();

  if (!props.featureCollection.features.length) {
    return;
  }

  frameFeatures();

  try {
    const nextDataSource = await GeoJsonDataSource.load(props.featureCollection, {
      clampToGround: false,
    });
    if (requestId !== renderRequestId || !viewer.value || viewer.value.isDestroyed()) {
      return;
    }

    dataSource.value = nextDataSource;
    viewer.value.dataSources.add(nextDataSource);
    scheduleViewerResize();
    applyEntityStyles();
    renderMapOverlays();
    renderDevices();
    updateScaleBar();
  } catch {
    imageryError.value = '地块图层加载失败，请检查 /api/map/layers 返回的 GeoJSON 结构。';
  }
}

function applyEntityStyles() {
  const currentDataSource = dataSource.value;
  if (!currentDataSource) {
    return;
  }

  currentDataSource.entities.values.forEach((entity) => {
    const properties = getEntityProperties(entity);
    const polygon = entity.polygon;
    if (!properties || !polygon) {
      return;
    }

    const style = resolvePlotVisualStyle(properties);
    const visualStatus = resolvePlotVisualStatus(properties);
    const isSelected = properties.plot_id === props.selectedPlotId;
    const warningMuted = visualStatus === 'abnormal' && !showReminderLayer.value;
    const baseAlpha = showMetricColor.value ? style.fillOpacity : 0.08;
    const alpha = warningMuted
      ? 0.16
      : Math.min(Math.max(baseAlpha * polygonAlpha.value + (isSelected ? 0.12 : 0), 0.08), 0.85);

    polygon.material = fillMaterial(
      properties.plot_id ?? '',
      Color.fromCssColorString(warningMuted ? '#d1d5db' : style.fillColor).withAlpha(alpha),
    );
    polygon.outline = new ConstantProperty(false);
  });
}

const lastFillByPlot = new Map<string, Color>();
const FILL_TRANSITION_MS = 450;

/**
 * 地块填充色渐变（改进思路 G）：回放换日期时从上一次的颜色过渡到新颜色；
 * 颜色没变或系统开启"减少动态效果"时直接使用目标色。
 */
function fillMaterial(plotId: string, target: Color) {
  const from = plotId ? lastFillByPlot.get(plotId) : undefined;
  if (plotId) lastFillByPlot.set(plotId, target);
  const reduceMotion = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
  if (!from || reduceMotion || Color.equals(from, target)) return new ColorMaterialProperty(target);
  const start = performance.now();
  const scratch = new Color();
  return new ColorMaterialProperty(new CallbackProperty(() => {
    const t = Math.min((performance.now() - start) / FILL_TRANSITION_MS, 1);
    return Color.lerp(from, target, t, scratch);
  }, false));
}

function renderMapOverlays() {
  renderOutlines();
  renderPlotLabels();
  renderRegionBoundaries();
}

function renderOutlines() {
  if (!viewer.value) {
    return;
  }

  clearOutlines();

  if (!showBoundaryLayer.value) {
    return;
  }

  props.featureCollection.features.forEach((feature) => {
    const style = resolvePlotVisualStyle(feature.properties);
    const isSelected = feature.properties.plot_id === props.selectedPlotId;
    const isHovered = !isSelected && Boolean(props.hoverPlotId) && feature.properties.plot_id === props.hoverPlotId;
    const visualStatus = resolvePlotVisualStatus(feature.properties);
    const warningMuted = visualStatus === 'abnormal' && !showReminderLayer.value;
    const reminderLevel = showReminderLayer.value ? feature.properties.max_reminder_level : null;
    const reminderAlert = reminderLevel === 'warning' || reminderLevel === 'critical';
    const reminderColor = reminderAlert ? resolveCssColor(reminderMeta(reminderLevel).color) : undefined;
    const rings = getOuterRings(feature.geometry);

    rings.forEach((ring) => {
      const positions = Cartesian3.fromDegreesArray(ring.flatMap(([lng, lat]) => [lng, lat]));
      if (isSelected || isHovered || reminderAlert || (style.pulse && !warningMuted)) {
        const glowColor = isSelected || isHovered ? '#FFFFFF' : reminderColor ?? style.outlineColor;
        const glow = viewer.value?.entities.add({
          properties: feature.properties,
          polyline: {
            positions,
            clampToGround: new ConstantProperty(true),
            width: isSelected ? 9 : isHovered ? 8 : 7,
            material: new ColorMaterialProperty(
              Color.fromCssColorString(glowColor).withAlpha(isSelected ? 0.45 : isHovered ? 0.3 : 0.35),
            ),
          },
        });
        if (glow) {
          outlineEntities.push(glow);
        }
      }

      const outline = viewer.value?.entities.add({
        properties: feature.properties,
        polyline: {
          positions,
          clampToGround: new ConstantProperty(true),
          width: style.outlineWidth + (isSelected ? 2 : 0),
          material: style.dashedOutline && !isSelected
            ? new PolylineDashMaterialProperty({
                color: Color.fromCssColorString(style.outlineColor).withAlpha(0.96),
                dashLength: 14,
              })
            : new ColorMaterialProperty(
                Color.fromCssColorString(
                  isSelected ? '#FFFFFF' : warningMuted ? '#9ca3af' : reminderColor ?? style.outlineColor,
                ).withAlpha(isSelected ? 1 : 0.92),
              ),
        },
      });

      if (outline) {
        outlineEntities.push(outline);
      }
    });
  });
}

function renderPlotLabels() {
  if (!viewer.value) {
    return;
  }

  clearLabels();

  props.featureCollection.features.forEach((feature) => {
    const center = getFeatureCenter(feature.geometry);
    const code = feature.properties.plot_code || feature.properties.plot_id;
    if (!center || !code) {
      return;
    }
    const value = feature.properties.value;
    const unit = props.valueUnit ?? feature.properties.unit ?? '';
    const label = value === null || value === undefined || value === ''
      ? `${code}\n无数据`
      : `${code}\n${typeof value === 'number' ? Number(value.toFixed(2)) : value} ${unit}`.trim();

    const entity = viewer.value?.entities.add({
      properties: feature.properties,
      position: Cartesian3.fromDegrees(center[0], center[1], 8),
      label: {
        text: label,
        font: '700 14px "Microsoft YaHei", sans-serif',
        fillColor: Color.WHITE,
        outlineColor: Color.fromCssColorString('#10291f'),
        outlineWidth: 4,
        style: LabelStyle.FILL_AND_OUTLINE,
        horizontalOrigin: HorizontalOrigin.CENTER,
        verticalOrigin: VerticalOrigin.CENTER,
        disableDepthTestDistance: Number.POSITIVE_INFINITY,
      },
    });

    if (entity) {
      labelEntities.push(entity);
    }
  });
}

function renderRegionBoundaries() {
  if (!viewer.value) {
    return;
  }

  clearRegionBoundaries();

  if (!showRegionLayer.value) {
    return;
  }

  const regionBounds = new Map<string, { west: number; south: number; east: number; north: number }>();
  props.featureCollection.features.forEach((feature) => {
    const region = feature.properties.region || '全部区域';
    getOuterRings(feature.geometry).flat().forEach(([lng, lat]) => {
      const bounds = regionBounds.get(region) ?? { west: lng, south: lat, east: lng, north: lat };
      bounds.west = Math.min(bounds.west, lng);
      bounds.south = Math.min(bounds.south, lat);
      bounds.east = Math.max(bounds.east, lng);
      bounds.north = Math.max(bounds.north, lat);
      regionBounds.set(region, bounds);
    });
  });

  regionBounds.forEach((bounds, region) => {
    const paddingLng = (bounds.east - bounds.west) * 0.12;
    const paddingLat = (bounds.north - bounds.south) * 0.18;
    const ring: Array<[number, number]> = [
      [bounds.west - paddingLng, bounds.south - paddingLat],
      [bounds.east + paddingLng, bounds.south - paddingLat],
      [bounds.east + paddingLng, bounds.north + paddingLat],
      [bounds.west - paddingLng, bounds.north + paddingLat],
      [bounds.west - paddingLng, bounds.south - paddingLat],
    ];
    const positions = Cartesian3.fromDegreesArray(ring.flatMap(([lng, lat]) => [lng, lat]));
    const outline = viewer.value?.entities.add({
      name: region,
      polyline: {
        positions,
        clampToGround: new ConstantProperty(true),
        width: 2,
        material: new PolylineDashMaterialProperty({
          color: Color.fromCssColorString('#38bdf8').withAlpha(0.92),
          dashLength: 20,
        }),
      },
    });
    if (outline) {
      regionBoundaryEntities.push(outline);
    }
  });
}

function clearOutlines() {
  if (!viewer.value || viewer.value.isDestroyed()) {
    outlineEntities.length = 0;
    return;
  }

  outlineEntities.splice(0).forEach((entity) => viewer.value?.entities.remove(entity));
}

function clearLabels() {
  if (!viewer.value || viewer.value.isDestroyed()) {
    labelEntities.length = 0;
    return;
  }

  labelEntities.splice(0).forEach((entity) => viewer.value?.entities.remove(entity));
}

function clearRegionBoundaries() {
  if (!viewer.value || viewer.value.isDestroyed()) {
    regionBoundaryEntities.length = 0;
    return;
  }

  regionBoundaryEntities.splice(0).forEach((entity) => viewer.value?.entities.remove(entity));
}

function clearDataSource() {
  clearOutlines();
  clearLabels();
  clearRegionBoundaries();

  if (dataSource.value && viewer.value && !viewer.value.isDestroyed()) {
    viewer.value.dataSources.remove(dataSource.value, true);
  }
  dataSource.value = undefined;
}

function getEntityProperties(entity: Entity | undefined): MapFeatureProperties | undefined {
  const rawProperties = entity?.properties;
  if (!rawProperties) {
    return undefined;
  }

  if ('getValue' in rawProperties) {
    return rawProperties.getValue(viewer.value?.clock.currentTime) as MapFeatureProperties;
  }

  return rawProperties as unknown as MapFeatureProperties;
}

function selectFeatureAtPosition(position: Cartesian2) {
  const pickedItems = viewer.value?.scene.drillPick(position) ?? [];
  const pickedEntity = pickedItems
    .map((item) => (item.id ?? item.primitive?.id) as Entity | undefined)
    .find((entity) => Boolean(getEntityProperties(entity)?.plot_id));
  const properties = getEntityProperties(pickedEntity) ?? getFeaturePropertiesAtPosition(position);

  if (properties?.plot_id) {
    emit('plot-click', properties);
  }
}

function getOuterRings(geometry: MapFeatureCollection['features'][number]['geometry']) {
  if (geometry.type === 'Polygon' && Array.isArray(geometry.coordinates)) {
    const ring = geometry.coordinates[0];
    return isRing(ring) ? [ring] : [];
  }

  if (geometry.type === 'MultiPolygon' && Array.isArray(geometry.coordinates)) {
    return geometry.coordinates
      .map((polygon) => (Array.isArray(polygon) ? polygon[0] : undefined))
      .filter(isRing);
  }

  return [];
}

function getFeatureCenter(geometry: MapFeatureCollection['features'][number]['geometry']) {
  const ring = getOuterRings(geometry)[0];
  if (!ring?.length) {
    return undefined;
  }

  let area = 0;
  let lngSum = 0;
  let latSum = 0;
  for (let i = 0; i < ring.length - 1; i += 1) {
    const [lngA, latA] = ring[i];
    const [lngB, latB] = ring[i + 1];
    const factor = lngA * latB - lngB * latA;
    area += factor;
    lngSum += (lngA + lngB) * factor;
    latSum += (latA + latB) * factor;
  }

  if (Math.abs(area) > 0.0000001) {
    return [lngSum / (3 * area), latSum / (3 * area)] as [number, number];
  }

  const totals = ring.reduce(
    (acc, [lng, lat]) => ({ lng: acc.lng + lng, lat: acc.lat + lat }),
    { lng: 0, lat: 0 },
  );
  return [totals.lng / ring.length, totals.lat / ring.length] as [number, number];
}

function isRing(value: unknown): value is Array<[number, number]> {
  return Array.isArray(value) && value.every(
    (position) =>
      Array.isArray(position)
      && typeof position[0] === 'number'
      && typeof position[1] === 'number',
  );
}

function getFeaturePropertiesAtPosition(position: ScreenSpaceEventHandler.PositionedEvent['position']) {
  if (!viewer.value) {
    return undefined;
  }

  const cartesian = viewer.value.scene.camera.pickEllipsoid(
    position,
    viewer.value.scene.globe.ellipsoid,
  );
  if (!cartesian) {
    return undefined;
  }

  const cartographic = Cartographic.fromCartesian(cartesian);
  const point: [number, number] = [
    CesiumMath.toDegrees(cartographic.longitude),
    CesiumMath.toDegrees(cartographic.latitude),
  ];

  return props.featureCollection.features.find((feature) =>
    getOuterRings(feature.geometry).some((ring) => pointInRing(point, ring)),
  )?.properties;
}

function pointInRing(point: [number, number], ring: Array<[number, number]>) {
  const [lng, lat] = point;
  let inside = false;

  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [lngI, latI] = ring[i];
    const [lngJ, latJ] = ring[j];
    const intersects = (latI > lat) !== (latJ > lat)
      && lng < ((lngJ - lngI) * (lat - latI)) / (latJ - latI) + lngI;

    if (intersects) {
      inside = !inside;
    }
  }

  return inside;
}

function zoomHome() {
  frameFeatures(true);
}

function scheduleViewerResize() {
  if (resizeFrameId) {
    window.cancelAnimationFrame(resizeFrameId);
  }
  resizeFrameId = window.requestAnimationFrame(() => {
    resizeFrameId = 0;
    const currentViewer = viewer.value;
    if (!currentViewer || currentViewer.isDestroyed()) {
      return;
    }
    currentViewer.forceResize();
  });
}

let framedExtentKey = '';

/**
 * 直接按地块坐标算包围球并同步设置相机（斜视 45°），不依赖数据源渲染就绪，
 * 避免窄容器或图层快速刷新时停在远景、地块挤成一团。
 * 范围不变时（如回放换日期）不重新取景，保留用户拖动后的视角；force 用于"回到默认视角"。
 */
function frameFeatures(force = false, ignorePadding = false) {
  const currentViewer = viewer.value;
  if (!currentViewer || currentViewer.isDestroyed()) return;
  const points = collectLonLatPoints(props.featureCollection.features);
  if (!points.length) return;
  const extentKey = points.length + ':' + [
    Math.min(...points.map((p) => p[0])), Math.min(...points.map((p) => p[1])),
    Math.max(...points.map((p) => p[0])), Math.max(...points.map((p) => p[1])),
  ].map((value) => value.toFixed(5)).join(',');
  if (!force && extentKey === framedExtentKey) return;
  framedExtentKey = extentKey;

  const sphere = BoundingSphere.fromPoints(points.map(([lon, lat]) => Cartesian3.fromDegrees(lon, lat)));
  // 打印时报告用分栏版式，没有浮层遮挡，按无边距取景。
  const outer = ignorePadding ? { top: 0, right: 0, bottom: 0, left: 0 } : padding.value;
  // 有浮层时取景再额外让出顶部指标选择（约 70 px）和底部图例（约 70 px）的位置。
  const hasOuter = outer.top + outer.right + outer.bottom + outer.left > 0;
  const pad = hasOuter
    ? { top: outer.top + 70, right: outer.right, bottom: outer.bottom + 70, left: outer.left }
    : outer;
  const canvas = currentViewer.scene.canvas;
  const width = canvas.clientWidth || 1;
  const height = canvas.clientHeight || 1;
  const padded = pad.top + pad.right + pad.bottom + pad.left > 0;
  // 有浮层遮挡时按可见区域占比拉远镜头，保证地块整体落在浮层之间。
  const visibleRatio = Math.min(
    Math.max((width - pad.left - pad.right) / width, 0.3),
    Math.max((height - pad.top - pad.bottom) / height, 0.3),
  );
  const range = sphere.radius * 2.4 / (padded ? visibleRatio : 1);
  currentViewer.camera.flyToBoundingSphere(sphere, {
    // 有边距时直接定位（动画结束后才能平移，会出现跳动）。
    duration: force && !padded && !ignorePadding ? 0.6 : 0,
    // 距离取包围球半径的 2.4 倍，给左下图例和右下比例尺留出边距。
    offset: new HeadingPitchRange(0, CesiumMath.toRadians(-50), range),
  });
  if (padded) {
    // 把画面中心平移到可见区域中心：按当前视距换算每像素对应的米数。
    const fovy = (currentViewer.camera.frustum as { fovy?: number }).fovy ?? CesiumMath.toRadians(60);
    const metersPerPixel = (2 * range * Math.tan(fovy / 2)) / height;
    const shiftX = ((pad.right - pad.left) / 2) * metersPerPixel;
    const shiftY = ((pad.bottom - pad.top) / 2) * metersPerPixel;
    if (shiftX) currentViewer.camera.moveRight(shiftX);
    if (shiftY) currentViewer.camera.moveDown(shiftY);
  }
  if (props.tightView && !force) {
    const height = currentViewer.camera.positionCartographic.height;
    currentViewer.camera.zoomIn(Math.max(height * 0.56, 1));
  }
}

function locateSelectedPlot() {
  if (!viewer.value || !props.selectedPlotId) {
    zoomHome();
    return;
  }

  const target = dataSource.value?.entities.values.find((entity) =>
    getEntityProperties(entity)?.plot_id === props.selectedPlotId,
  );
  if (target) {
    void viewer.value.flyTo(target, { duration: 0.8 });
  } else {
    zoomHome();
  }
}

function zoomIn() {
  viewer.value?.camera.zoomIn();
}

function zoomOut() {
  viewer.value?.camera.zoomOut();
}

function renderDevices() {
  clearDevices();
  const currentViewer = viewer.value;
  if (!currentViewer || currentViewer.isDestroyed() || !layerState.devices) {
    return;
  }
  props.devices.forEach((device) => {
    const offline = device.status !== 'online';
    const isStation = device.device_type === 'weather_station';
    const entity = currentViewer.entities.add({
      name: device.device_name,
      position: Cartesian3.fromDegrees(device.location.lon, device.location.lat, 10),
      point: {
        pixelSize: isStation ? 13 : 9,
        color: offline
          ? Color.fromCssColorString('#FFFFFF').withAlpha(0.4)
          : Color.fromCssColorString(isStation ? '#C99A2E' : '#FFFFFF'),
        outlineColor: Color.fromCssColorString(offline ? '#6B7280' : isStation ? '#7A5A12' : '#247452'),
        outlineWidth: isStation ? 3 : 2,
        disableDepthTestDistance: Number.POSITIVE_INFINITY,
      },
      label: isStation || offline
        ? {
            text: offline ? `${device.device_code} 离线` : device.device_code,
            font: '600 12px "Microsoft YaHei", sans-serif',
            fillColor: Color.WHITE,
            outlineColor: Color.fromCssColorString('#10291f'),
            outlineWidth: 3,
            style: LabelStyle.FILL_AND_OUTLINE,
            pixelOffset: new Cartesian2(0, -16),
            disableDepthTestDistance: Number.POSITIVE_INFINITY,
          }
        : undefined,
    });
    deviceEntities.push(entity);
  });
}

function clearDevices() {
  if (!viewer.value || viewer.value.isDestroyed()) {
    deviceEntities.length = 0;
    return;
  }
  deviceEntities.splice(0).forEach((entity) => viewer.value?.entities.remove(entity));
}

/** 状态色是 CSS 变量，Cesium 需要具体颜色值。 */
function resolveCssColor(value: string): string {
  const match = /^var\((--[^)]+)\)$/.exec(value.trim());
  if (!match || !containerRef.value) {
    return value;
  }
  return getComputedStyle(containerRef.value).getPropertyValue(match[1]).trim() || '#EA580C';
}
</script>

<style scoped>
.map-panel {
  overflow: hidden;
  border: 1px solid var(--rf-border);
  border-radius: var(--rf-radius-map);
  background: #e7e6e0;
}

.map-panel__layers {
  position: absolute;
  z-index: 3;
  top: 16px;
  left: calc(64px + var(--rf-map-pad-left, 0px));
  display: grid;
  gap: 6px;
  min-width: 132px;
  padding: 10px 12px;
  border: 1px solid var(--rf-border-soft);
  border-radius: var(--rf-radius-lg);
  background: rgba(255, 255, 255, 0.96);
  box-shadow: var(--rf-shadow-overlay);
  color: var(--rf-text);
  font-size: 13px;
}

.map-panel__layers label {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
}

.map-panel__layers input {
  accent-color: var(--rf-primary);
}

.map-panel__scale {
  position: absolute;
  z-index: 2;
  right: calc(16px + var(--rf-map-pad-right, 0px));
  bottom: calc(16px + var(--rf-map-pad-bottom, 0px));
  display: grid;
  justify-items: end;
  gap: 2px;
  padding: 4px 8px;
  border-radius: var(--rf-radius);
  background: rgba(255, 255, 255, 0.86);
  color: var(--rf-text);
  font-size: 12px;
  font-variant-numeric: tabular-nums;
}

.map-panel__scale-bar {
  display: block;
  height: 6px;
  border: 2px solid var(--rf-text);
  border-top: 0;
}

.map-panel__tools button.is-active {
  border-color: var(--rf-primary);
  color: var(--rf-primary);
}

.map-panel__header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 14px;
  border-bottom: 1px solid rgba(237, 242, 239, 0.86);
  background: #fff;
  padding: 16px 18px;
}

.map-panel__header h2 {
  margin: 0;
  font-size: 16px;
  font-weight: 850;
}

.map-panel__header p {
  margin: 4px 0 0;
  color: var(--rf-text-muted);
  font-size: 12px;
}

.map-panel__canvas {
  position: relative;
  overflow: hidden;
  min-width: 0;
  background: #e7e6e0;
}



.map-panel__cesium {
  position: absolute;
  inset: 0;
}

.map-panel__cesium :deep(.cesium-viewer),
.map-panel__cesium :deep(.cesium-viewer-cesiumWidgetContainer),
.map-panel__cesium :deep(.cesium-widget),
.map-panel__cesium :deep(canvas) {
  width: 100%;
  height: 100%;
}

.map-panel__notice,
.map-panel__empty,
.map-panel__legend,
.map-panel__tools,
.map-panel__filters {
  position: absolute;
  z-index: 2;
}

.map-panel__filters {
  top: 16px;
  left: calc(50% + (var(--rf-map-pad-left, 0px) - var(--rf-map-pad-right, 0px)) / 2);
  width: calc(100% - 24px - var(--rf-map-pad-left, 0px) - var(--rf-map-pad-right, 0px));
  max-width: 920px;
  transform: translateX(-50%);
}

.map-panel__notice {
  top: 92px;
  left: 16px;
  max-width: 560px;
  border: 1px solid var(--rf-border-soft);
  border-radius: var(--rf-radius);
  background: rgba(255, 255, 255, 0.93);
  box-shadow: var(--rf-shadow-soft);
  color: #22513a;
  font-size: 13px;
  padding: 8px 12px;
}

.map-panel__notice--error {
  border-color: #fecaca;
  background: rgba(255, 245, 245, 0.94);
  color: #b91c1c;
}

.map-panel__empty {
  top: 50%;
  left: 50%;
  border-radius: var(--rf-radius);
  background: rgba(255, 255, 255, 0.92);
  color: var(--rf-text-muted);
  padding: 12px 16px;
  transform: translate(-50%, -50%);
}

.map-panel__legend {
  bottom: calc(16px + var(--rf-map-pad-bottom, 0px));
  left: calc(16px + var(--rf-map-pad-left, 0px));
}

.map-panel__tools {
  display: grid;
  gap: 8px;
}

.map-panel__tools--left {
  top: 16px;
  left: calc(16px + var(--rf-map-pad-left, 0px));
}

.map-panel__tools--right {
  top: 16px;
  right: calc(16px + var(--rf-map-pad-right, 0px));
}

.map-panel__tools button {
  display: grid;
  width: 40px;
  height: 40px;
  place-items: center;
  border: 1px solid rgba(230, 238, 234, 0.72);
  border-radius: 8px;
  background: rgba(255, 255, 255, 0.78);
  box-shadow: none;
  color: var(--rf-text);
  cursor: pointer;
  font-size: 17px;
  transition: color 0.15s ease, background 0.15s ease, transform 0.15s ease;
}

.map-panel__tools button:hover {
  background: #fff;
  color: var(--rf-primary);
  transform: translateY(-1px);
}

:deep(.cesium-viewer-bottom),
:deep(.cesium-viewer-toolbar) {
  display: none;
}

@media (max-width: 720px) {
  .map-panel__filters {
    top: 12px;
    width: calc(100% - 28px);
  }

  .map-panel__tools {
    gap: 6px;
  }

  .map-panel__tools--left,
  .map-panel__tools--right {
    top: 12px;
  }

  .map-panel__tools--left {
    left: 12px;
  }

  .map-panel__tools--right {
    right: 12px;
  }

  .map-panel__tools button {
    width: 36px;
    height: 36px;
    border-radius: 8px;
    font-size: 16px;
  }

  .map-panel__legend {
    right: 12px;
    bottom: 12px;
    left: 12px;
    padding: 10px;
  }

  /* 手机上图例占满底部，比例尺移到图例上方右侧，避免压住"异常读数"。 */
  .map-panel__scale {
    right: 12px;
    bottom: 112px;
  }
}

.map-panel__snapshot {
  display: none;
}

/* 打印模式（html.rf-print）：隐藏 WebGL 画布，换成等比缩放的快照；容器高度跟随快照，避免裁切或拉伸。 */
html.rf-print .map-panel__canvas:has(.map-panel__snapshot[src]) {
  height: auto !important;
  min-height: 0 !important;
  background: #fff;
}

html.rf-print .map-panel__snapshot[src] {
  display: block;
  width: 100%;
  height: auto;
}

html.rf-print .map-panel__snapshot[src] ~ .map-panel__notice {
  display: none;
}

html.rf-print .map-panel__canvas:has(.map-panel__snapshot[src]) .map-panel__cesium {
  display: none;
}
</style>
