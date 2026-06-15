<template>
  <Card class="chart-card min-w-0 rounded-[12px] border-[var(--rf-border-soft)] bg-[rgba(255,255,255,0.78)] shadow-none backdrop-blur-xl">
    <CardHeader class="flex flex-row items-start justify-between gap-3.5 border-b border-[var(--rf-border-soft)] px-4 py-3">
      <div>
        <CardTitle class="m-0 text-base font-bold leading-tight text-[var(--rf-text)]">{{ title }}</CardTitle>
        <CardDescription v-if="description" class="mt-1 text-xs leading-normal text-[var(--rf-text-muted)]">{{ description }}</CardDescription>
      </div>
      <slot name="extra" />
    </CardHeader>
    <CardContent class="min-w-0 px-4 py-3">
      <LoadingState v-if="loading" :height="height" />
      <ErrorState v-else-if="error" :message="error" compact />
      <EmptyState v-else-if="empty" :description="emptyText" compact />
      <slot v-else />
    </CardContent>
  </Card>
</template>

<script setup lang="ts">
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';

import EmptyState from './EmptyState.vue';
import ErrorState from './ErrorState.vue';
import LoadingState from './LoadingState.vue';

withDefaults(
  defineProps<{
    title: string;
    description?: string;
    loading?: boolean;
    error?: string;
    empty?: boolean;
    emptyText?: string;
    height?: number;
  }>(),
  {
    description: '',
    loading: false,
    error: '',
    empty: false,
    emptyText: '暂无可展示数据',
    height: 240,
  },
);
</script>
