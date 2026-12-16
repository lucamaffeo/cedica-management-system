import './assets/main.css'

import { createApp } from 'vue'
import { createPinia } from 'pinia'
import { install } from 'vue3-recaptcha-v2'

import App from './App.vue'
import router from './router'

const app = createApp(App)

app.use(createPinia())
app.use(install, {
  // Clave pública del sitio. Si no se define, se usa la clave de prueba de
  // Google (solo para desarrollo: el widget siempre valida).
  sitekey: import.meta.env.VITE_RECAPTCHA_SITE_KEY || '6LeIxAcTAAAAAJcZVRqyHh71UMIEGNQ_MXjiZKhI',
  language: 'es-419',
  theme: 'dark',
  'error-callback': (err) => {
    console.error('Error al cargar reCAPTCHA:', err);
  }
});
app.use(router)

app.mount('#app')
