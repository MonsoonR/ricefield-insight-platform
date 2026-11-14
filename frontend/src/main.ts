import { createPinia } from 'pinia';
import { createApp } from 'vue';

import App from './App.vue';
import router from './router';
import './styles/global.css';
import { installPrintMode } from './utils/printReport';

installPrintMode();

createApp(App)
  .use(createPinia())
  .use(router)
  .mount('#app');
