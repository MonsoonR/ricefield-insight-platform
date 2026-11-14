<template>
  <article
    class="reminder-card"
    :class="{ 'reminder-card--active': active, 'reminder-card--compact': compact }"
    :style="{ '--level-color': meta.color, '--level-bg': meta.background, '--level-line': meta.border }"
  >
    <button type="button" class="reminder-card__body" :aria-pressed="active" @click="emit('select', reminder)">
      <span class="reminder-card__level">{{ meta.label }}</span>
      <span class="reminder-card__main">
        <span class="reminder-card__title">{{ reminder.title }}</span>
        <span class="reminder-card__meta">
          {{ categoryText }} · {{ reminder.rule_code }} · {{ formatTime(reminder.triggered_at) }}
          <template v-if="!reminder.resolved_at"> · 未解除</template>
        </span>
        <span v-if="!compact" class="reminder-card__message">{{ reminder.message }}</span>
      </span>
    </button>
  </article>
</template>

<script setup lang="ts">
import { computed } from 'vue';

import type { Reminder } from '@/types/api';
import { reminderCategoryLabel, reminderMeta } from '@/utils/status';

const props = withDefaults(defineProps<{
  reminder: Reminder;
  active?: boolean;
  compact?: boolean;
}>(), {
  active: false,
  compact: false,
});

const emit = defineEmits<{ select: [reminder: Reminder] }>();

const meta = computed(() => reminderMeta(props.reminder.level));
const categoryText = computed(() => reminderCategoryLabel[props.reminder.category] ?? props.reminder.category);

function formatTime(value: string) {
  return value.slice(5, 16).replace('T', ' ');
}
</script>

<style scoped>
.reminder-card {
  border: 1px solid var(--rf-border-soft);
  border-left: 3px solid var(--level-color);
  border-radius: var(--rf-radius);
  background: var(--rf-surface);
  transition: border-color 0.15s ease, background 0.15s ease;
}

/* 紧凑版用在面板内部：去掉外框，只留左侧级别色条和底部分隔线，避免"卡片套卡片"（改进思路 C）。 */
.reminder-card--compact:not(.reminder-card--active) {
  border-top-color: transparent;
  border-right-color: transparent;
  border-radius: 0 var(--rf-radius) var(--rf-radius) 0;
  background: var(--rf-bg-subtle);
}

.reminder-card--active {
  border-color: var(--level-line);
  border-left-color: var(--level-color);
  background: var(--level-bg);
}

.reminder-card__body {
  display: flex;
  width: 100%;
  gap: 10px;
  padding: 10px 12px;
  border: 0;
  background: transparent;
  color: inherit;
  text-align: left;
  cursor: pointer;
}

.reminder-card--compact .reminder-card__body {
  padding: 8px 10px;
}

.reminder-card__level {
  flex: none;
  align-self: flex-start;
  padding: 1px 6px;
  border: 1px solid var(--level-line);
  border-radius: var(--rf-radius-tag);
  background: var(--level-bg);
  color: var(--level-color);
  font-size: 12px;
  font-weight: 650;
  line-height: 1.5;
}

.reminder-card__main {
  display: grid;
  min-width: 0;
  gap: 2px;
}

.reminder-card__title {
  overflow: hidden;
  color: var(--rf-text);
  font-size: 13px;
  font-weight: 650;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.reminder-card__meta {
  color: var(--rf-text-muted);
  font-size: 12px;
}

.reminder-card__message {
  color: var(--rf-text-muted);
  font-size: 12px;
  line-height: 1.5;
}
</style>
