<template>
  <Card class="stat-card min-w-0 rounded-[var(--rf-radius-lg)] border-[var(--rf-border-soft)] bg-white shadow-none" :style="toneStyle">
    <CardContent class="relative flex min-h-[102px] flex-col justify-center gap-2 p-4">
      <span class="pr-6 text-xs text-[var(--rf-text-muted)]">{{ label }}</span>
      <component :is="icon" v-if="icon" class="absolute right-4 top-4 size-4 text-[var(--tone)] opacity-70" />
      <strong class="break-words text-[25px] font-semibold leading-tight tabular-nums text-[var(--rf-primary-dark)]">{{ value }}</strong>
      <small v-if="note" class="text-[11px] leading-snug text-[var(--rf-text-soft)]">{{ note }}</small>
    </CardContent>
  </Card>
</template>
<script setup lang="ts">
import { computed } from 'vue';
import type { Component } from 'vue';

import { Card, CardContent } from '@/components/ui/card';

const props = withDefaults(
  defineProps<{
    label: string;
    value: string | number;
    note?: string;
    tone?: 'green' | 'blue' | 'purple' | 'orange' | 'red' | 'cyan' | 'yellow';
    icon?: Component;
    fallbackIcon?: string;
  }>(),
  {
    note: '',
    tone: 'green',
    icon: undefined,
    fallbackIcon: '●',
  },
);

const toneMap = {
  green: 'var(--rf-primary)',
  cyan: 'var(--rf-teal)',
  blue: 'var(--rf-info)',
  purple: 'var(--rf-purple)',
  yellow: 'var(--rf-warning)',
  orange: 'var(--rf-warning)',
  red: 'var(--rf-error)',
};

const toneStyle = computed(() => ({
  '--tone': toneMap[props.tone],
}));
</script>
