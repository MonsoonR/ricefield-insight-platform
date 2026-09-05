<script setup lang="ts">
import { computed } from 'vue';
import { Badge } from '@/components/ui/badge';
import { statusMetaFromQuality } from '@/utils/status';
const props = defineProps<{ status: string; label?: string }>();
const meta = computed(() => statusMetaFromQuality(props.status));
</script>
<template>
  <Badge variant="outline" class="rounded px-2 py-0.5 text-[11px] font-medium" :style="{ background: meta.background, borderColor: meta.border, color: meta.color }">{{ label ?? meta.label }}</Badge>
</template>
