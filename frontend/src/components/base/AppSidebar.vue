<script setup lang="ts">
import { BarChart3, BookOpen, Gauge, LandPlot, Map, TriangleAlert } from 'lucide-vue-next';
import { getTwinNavigationItems } from '@/services/pageLinkage';
const icons = [Gauge, Map, LandPlot, BarChart3, TriangleAlert, BookOpen];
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
        class="flex min-h-11 items-center gap-3 rounded-md px-3 py-3 text-[13px] font-medium text-[var(--rf-text-muted)] transition-colors hover:bg-[var(--rf-bg)] hover:text-[var(--rf-primary)] [&.router-link-active]:bg-[var(--rf-primary-soft)] [&.router-link-active]:text-[var(--rf-primary-dark)]">
        <component :is="item.icon" class="size-[18px] shrink-0" :stroke-width="1.6" />
        <span>{{ item.label }}</span>
      </RouterLink>
    </nav>
    <div class="border-t border-[var(--rf-border-soft)] px-3 pt-5 text-[11px] leading-6 text-[var(--rf-text-soft)]">模拟演示数据<br>边界与观测由程序生成</div>
  </aside>
</template>
