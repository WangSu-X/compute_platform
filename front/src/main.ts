import { createApp } from 'vue'
import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import ElementPlus from 'element-plus'
import { createPinia } from 'pinia'
import 'element-plus/dist/index.css'
import App from './App.vue'
import { router } from './router'
import './styles/main.css'

createApp(App)
  .use(createPinia())
  .use(router)
  .use(ElementPlus)
  .use(VueQueryPlugin, { queryClient: new QueryClient() })
  .mount('#app')
