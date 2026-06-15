<script setup lang="ts">
defineProps<{
  title?: string;
  description?: string;
}>();
</script>

<template>
  <aside class="min-w-0 rounded-[12px] border border-[var(--rf-border-soft)] bg-[rgba(255,255,255,0.78)] shadow-none backdrop-blur-xl">
    <header
      v-if="title || description || $slots.actions"
      class="flex items-start justify-between gap-4 border-b border-[var(--rf-border-soft)] px-4 py-3"
    >
      <div class="min-w-0">
        <h2 v-if="title" class="truncate text-sm font-extrabold text-[var(--rf-text)]">{{ title }}</h2>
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
