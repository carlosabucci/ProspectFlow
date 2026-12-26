import { defineConfig } from 'vite';

const backend = process.env.PROSPECTFLOW_API_ORIGIN ?? 'http://127.0.0.1:5050';
export default defineConfig(({ command }) => ({
  base: command === 'build' ? '/web-assets/' : '/',
  server: {
    host: '127.0.0.1',
    proxy: { '/api': backend },
  },
}));
