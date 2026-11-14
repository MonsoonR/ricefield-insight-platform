<template>
  <div class="app-shell min-h-screen bg-[var(--rf-bg)] text-[var(--rf-text)]">
    <div class="app-shell__body flex min-h-screen">
      <AppSidebar class="no-print hidden lg:flex" />
      <div class="flex min-w-0 flex-1 flex-col">
        <AppHeader class="no-print" />
        <main class="app-main min-w-0 flex-1 p-4 md:p-5 lg:p-6">
          <slot />
        </main>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import AppHeader from './AppHeader.vue';
import AppSidebar from './AppSidebar.vue';
</script>
