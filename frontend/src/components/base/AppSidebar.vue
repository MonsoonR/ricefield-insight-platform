<script setup lang="ts">
import { BarChart3, BookOpen, Droplets, Gauge, LandPlot, Map, TriangleAlert } from 'lucide-vue-next';
import { getTwinNavigationItems } from '@/services/pageLinkage';
const icons = [Gauge, Map, LandPlot, BarChart3, TriangleAlert, Droplets, BookOpen];
const items = getTwinNavigationItems().map((item, index) => ({ ...item, icon: icons[index] }));
</script>
<template>
  <aside class="sticky top-0 flex h-screen w-[var(--rf-sidebar-width)] shrink-0 flex-col border-r border-[var(--rf-border-soft)] bg-white px-3 py-7">
    <RouterLink to="/overview" class="mb-10 flex flex-col items-center gap-3 text-[var(--rf-primary-dark)] no-underline">
      <LandPlot class="size-10" :stroke-width="1.4" />
      <span class="text-[17px] font-semibold tracking-wide">稻田智研平台</span>
      <span class="text-[10px] tracking-[0.15em] text-[var(--rf-text-soft)]">RICEFIELD INSIGHT</span>
    </RouterLink>
    <nav aria-label="主导航" class="flex flex-1 flex-col gap-2">
      <RouterLink v-for="item in items" :key="item.path" :to="item.path"
        class="nav-item relative flex min-h-11 items-center gap-3 rounded-md px-3 py-3 text-[13px] font-medium text-[var(--rf-text-muted)] transition-colors hover:bg-[var(--rf-bg)] hover:text-[var(--rf-text)] [&.router-link-active]:bg-[var(--rf-bg)] [&.router-link-active]:font-semibold [&.router-link-active]:text-[var(--rf-text)]">
        <component :is="item.icon" class="size-[18px] shrink-0" :stroke-width="1.6" />
        <span>{{ item.label }}</span>
      </RouterLink>
    </nav>
    <div class="border-t border-[var(--rf-border-soft)] px-3 pt-4 text-[11px] leading-5 text-[var(--rf-text-soft)]">稻田水分管理<br>与生育期数字孪生</div>
  </aside>
</template>

<style scoped>
/* 选中态：中性底色 + 左侧主色短竖条，主绿只做标记，不铺大面积（改进思路 B）。 */
.nav-item.router-link-active::before {
  position: absolute;
  top: 10px;
  bottom: 10px;
  left: 0;
  width: 3px;
  border-radius: 3px;
  background: var(--rf-primary);
  content: '';
}

.nav-item.router-link-active :deep(svg) {
  color: var(--rf-primary);
}
</style>
