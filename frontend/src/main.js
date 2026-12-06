import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import './index.css'

// The FrappeUI plugin is not installed: it exists only to provide the v1
// resources Options API, and this app calls whitelisted methods directly.
createApp(App).use(router).mount('#app')
