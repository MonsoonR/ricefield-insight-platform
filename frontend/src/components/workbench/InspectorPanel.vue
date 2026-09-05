<script setup lang="ts">
defineProps<{
  title?: string;
  description?: string;
}>();
</script>

<template>
  <aside class="min-w-0 rounded-[8px] border border-[var(--rf-border-soft)] bg-white shadow-none">
    <header
      v-if="title || description || $slots.actions"
      class="flex items-start justify-between gap-4 border-b border-[var(--rf-border-soft)] px-4 py-3"
    >
      <div class="min-w-0">
        <h2 v-if="title" class="truncate text-sm font-semibold text-[var(--rf-text)]">{{ title }}</h2>
        <p v-if="description" class="mt-1 text-xs text-[var(--rf-text-muted)]">{{ description }}</p>
      </div>
      <div v-if="$slots.actions" class="flex shrink-0 items-center gap-2">
        <slot name="actions" />
      </div>
    </header>
    <div class="p-4">
      <slot />
    </div>
  </aside>
</template>
