<script setup lang="ts">
import PageContainer from '@/components/base/PageContainer.vue';
defineProps<{ title: string; description?: string }>();
</script>
<template>
  <PageContainer :title="title" :description="description">
    <template v-if="$slots.actions" #actions><slot name="actions" /></template>
  </PageContainer>
</template>
