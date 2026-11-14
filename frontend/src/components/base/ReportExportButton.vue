<template>
  <Button
    variant="outline"
    class="no-print"
    :disabled="disabled || busy"
    title="用浏览器打印导出报告，可在打印对话框中选择“另存为 PDF”"
    @click="exportReport"
  >
    <Printer :size="16" />
    {{ busy ? '准备中…' : '导出报告' }}
  </Button>
</template>

<script setup lang="ts">
import { Printer } from 'lucide-vue-next';
import { ref } from 'vue';

import { Button } from '@/components/ui/button';
import { printReport } from '@/utils/printReport';

const props = withDefaults(defineProps<{ fileName: string; disabled?: boolean }>(), { disabled: false });

const busy = ref(false);

async function exportReport() {
  busy.value = true;
  try {
    await printReport(props.fileName);
  } finally {
    busy.value = false;
  }
}
</script>
