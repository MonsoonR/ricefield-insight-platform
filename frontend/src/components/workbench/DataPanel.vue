<script setup lang="ts">
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';

defineProps<{
  title?: string;
  description?: string;
}>();
</script>

<template>
  <Card class="rounded-[8px] border-[var(--rf-border-soft)] bg-white shadow-none">
    <CardHeader
      v-if="title || description || $slots.actions"
      class="flex flex-row items-start justify-between gap-4 border-b border-[var(--rf-border-soft)] px-4 py-3"
    >
      <div class="min-w-0">
        <CardTitle v-if="title" class="truncate text-sm font-semibold text-[var(--rf-primary-dark)]">{{ title }}</CardTitle>
        <CardDescription v-if="description" class="mt-1 text-xs text-[var(--rf-text-muted)]">
          {{ description }}
        </CardDescription>
      </div>
      <div v-if="$slots.actions" class="flex shrink-0 items-center gap-2">
        <slot name="actions" />
      </div>
    </CardHeader>
    <CardContent class="p-4">
      <slot />
    </CardContent>
  </Card>
</template>
