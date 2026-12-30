import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import router from './router'
import { useThemeStore } from './stores/theme'
import { registerServiceWorker } from './utils/push'
import './style.css'

const app = createApp(App)
const pinia = createPinia()

app.use(pinia)
useThemeStore(pinia).init()
app.use(router)
app.mount('#app')

if (import.meta.env.PROD) {
  registerServiceWorker()
}
