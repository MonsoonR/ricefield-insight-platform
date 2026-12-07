import { createRouter, createWebHistory } from 'vue-router';

import MainLayout from '@/layouts/MainLayout.vue';

export const routes = [
  {
    path: '/',
    component: MainLayout,
    redirect: '/overview',
    children: [
      {
        path: 'overview',
        name: 'overview',
        component: () => import('@/pages/OverviewPage.vue'),
        meta: { title: '场景驾驶舱', subtitle: '一屏看全场：地图、地块状态、生育期时间轴与当日提醒。' },
      },
      {
        path: 'map-twin',
        name: 'map-twin',
        component: () => import('@/pages/MapAnalysisPage.vue'),
        meta: { title: '地图孪生', subtitle: '在卫星底图上按指标给地块着色，查看设备、提醒与单块田的变化。' },
      },
      {
        path: 'metric-compare',
        name: 'metric-compare',
        component: () => import('@/pages/MetricComparePage.vue'),
        meta: { title: '指标对比', subtitle: '同一指标下 8 块田的走势与当日差异，水位按偏离目标区间比较。' },
      },
      {
        path: 'plot-detail/:plotId?',
        name: 'plot-detail',
        component: () => import('@/pages/PlotDetailPage.vue'),
        meta: { title: '地块画像', subtitle: '一块田的生育进度、水分管理、指标、提醒与农事。' },
      },
      {
        path: 'warnings',
        name: 'warnings',
        component: () => import('@/pages/WarningAnalysisPage.vue'),
        meta: { title: '预警提醒', subtitle: '水分、环境、生育期、设备与数据质量五类智能提醒，可追溯规则与读数。' },
      },
      {
        path: 'irrigation-scenarios',
        name: 'irrigation-scenarios',
        component: () => import('@/pages/IrrigationScenarioPage.vue'),
        meta: { title: '情景推演', subtitle: '同一季气象下比较常规淹灌与干湿交替的灌水量、水位过程与敏感期缺水风险。' },
      },
      {
        path: 'system-docs',
        name: 'system-docs',
        component: () => import('@/pages/SystemDocsPage.vue'),
        meta: { title: '系统说明', subtitle: '平台定位、架构、数据阶段、提醒规则与指标字典。' },
      },
    ],
  },
];

const router = createRouter({
  history: createWebHistory(),
  routes,
});

export default router;
