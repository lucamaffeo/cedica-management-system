import { defineStore } from 'pinia';
import { useApiStore } from './apiStore'; // Importa el store global de la API

// Convierte { campo: ["mensaje", ...] } del backend en un texto legible
const formatErrors = (errors) =>
  Object.values(errors)
    .flat()
    .map((message) => (typeof message === 'string' ? message : JSON.stringify(message)))
    .join(' ');

export const useContactStore = defineStore('contact', {
  state: () => ({
    loading: false,
    error: null,
    success: null, // Propiedad para manejar mensajes de éxito
  }),
  actions: {
    async sendMessage(message) {
      this.loading = true;
      this.error = null;
      this.success = null;

      try {
        // Obtén apiClient del apiStore
        const apiStore = useApiStore();
        const response = await apiStore.apiClient.post('/api/messages', message);

        if (response.status === 201) {
          this.success = 'Mensaje enviado correctamente.';
        }
      } catch (err) {
        if (err.response?.status === 429) {
          this.error = 'Enviaste demasiados mensajes. Esperá un momento y volvé a intentar.';
        } else if (err.response?.data?.errors) {
          this.error = formatErrors(err.response.data.errors);
        } else {
          this.error = 'Error desconocido al enviar el mensaje.';
        }
      } finally {
        this.loading = false;
      }
    },
  },
});
