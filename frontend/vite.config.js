import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

const backend = `http://127.0.0.1:${process.env.TALENTDESK_API_PORT || '8000'}`;

export default defineConfig({
  plugins: [react()],
  server: { port: 5173, proxy: { '/api': backend, '/admin': backend, '/media': backend } },
});
