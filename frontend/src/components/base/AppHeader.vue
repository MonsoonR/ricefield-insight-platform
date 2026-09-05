<script setup lang="ts">
import { CircleHelp, Menu } from 'lucide-vue-next';
import { computed, ref, watch } from 'vue';
import { useRoute } from 'vue-router';
import { Button } from '@/components/ui/button';
import { Sheet, SheetContent, SheetDescription, SheetTitle, SheetTrigger } from '@/components/ui/sheet';
import AppSidebar from './AppSidebar.vue';
const route = useRoute();
const menuOpen = ref(false);
const title = computed(() => String(route.meta.title || '稻田智研平台'));
watch(() => route.fullPath, () => { menuOpen.value = false; });
</script>
<template>
  <header class="flex h-14 shrink-0 items-center justify-between gap-3 border-b border-[var(--rf-border-soft)] bg-white px-4 lg:px-6">
    <div class="flex min-w-0 items-center gap-3 text-xs text-[var(--rf-text-muted)]">
      <Sheet v-model:open="menuOpen">
        <SheetTrigger as-child>
          <Button variant="ghost" size="icon" class="lg:hidden" aria-label="打开页面导航"><Menu class="size-5" /></Button>
        </SheetTrigger>
        <SheetContent side="left" class="w-[250px] bg-white p-0">
          <SheetTitle class="sr-only">页面导航</SheetTitle>
          <SheetDescription class="sr-only">切换稻田智研平台的六个页面</SheetDescription>
          <AppSidebar class="w-full border-0" />
        </SheetContent>
      </Sheet>
      <span class="hidden sm:inline">工作空间</span>
      <span class="hidden text-[var(--rf-border)] sm:inline" aria-hidden="true">/</span>
      <span class="truncate text-[var(--rf-text)]">{{ title }}</span>
    </div>
    <div class="flex shrink-0 items-center gap-4">
      <span class="hidden items-center gap-2 text-xs text-[var(--rf-text-muted)] sm:inline-flex"><i class="size-1.5 rounded-full bg-[var(--rf-primary)]" />程序生成 · 演示场景</span>
      <RouterLink to="/system-docs" aria-label="查看系统说明" class="grid size-8 place-items-center rounded-md text-[var(--rf-text-muted)] hover:bg-[var(--rf-primary-soft)]"><CircleHelp class="size-[18px]" /></RouterLink>
    </div>
  </header>
</template>
