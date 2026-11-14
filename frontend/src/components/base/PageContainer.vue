<script setup lang="ts">
import { computed } from 'vue';
import { useRoute } from 'vue-router';
const props = defineProps<{ title?: string; description?: string; breadcrumb?: string }>();
const route = useRoute();
const heading = computed(() => props.title || String(route.meta.title || ''));
const subtitle = computed(() => props.description || String(route.meta.subtitle || ''));
</script>
<template>
  <section class="page-container flex min-w-0 flex-col gap-5">
    <header v-if="heading || $slots.actions" class="page-container__header flex flex-wrap items-center justify-between gap-4 pb-1">
      <div class="min-w-0">
        <p v-if="breadcrumb" class="mb-2 text-xs text-[var(--rf-text-soft)]">{{ breadcrumb }}</p>
        <h1 class="text-2xl font-semibold leading-tight tracking-tight text-[var(--rf-primary-dark)]">{{ heading }}</h1>
        <p v-if="subtitle" class="mt-2 max-w-3xl text-[13px] leading-relaxed text-[var(--rf-text-muted)]">{{ subtitle }}</p>
      </div>
      <div v-if="$slots.actions" class="flex flex-wrap items-center gap-2"><slot name="actions" /></div>
    </header>
    <slot />
  </section>
</template>
