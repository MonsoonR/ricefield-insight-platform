<template>
  <span v-if="quiet && meta.level === 'normal'" class="status-tag--quiet">{{ quietLabel }}</span>
  <Badge
    v-else
    variant="outline"
    class="rounded px-2 py-0.5 text-[11px] font-medium"
    :style="badgeStyle"
  >
    {{ meta.label }}
  </Badge>
</template>

<script setup lang="ts">
import { computed } from 'vue';

import { Badge } from '@/components/ui/badge';
import { statusMetaFromQuality } from '@/utils/status';

const props = withDefaults(
  defineProps<{
    status?: string | null;
    /** 读数质量正常时只显示一行浅灰文字，不打彩色标签（"正常安静、异常显眼"）。 */
    quiet?: boolean;
    quietLabel?: string;
  }>(),
  { status: null, quiet: false, quietLabel: '正常' },
);

const meta = computed(() => statusMetaFromQuality(props.status));

const badgeStyle = computed(() => {
  return {
    background: meta.value.background,
    borderColor: meta.value.border,
    color: meta.value.color,
  };
});
</script>

<style scoped>
.status-tag--quiet {
  color: var(--rf-text-soft);
  font-size: 12px;
}
</style>
