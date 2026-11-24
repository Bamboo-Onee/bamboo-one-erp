/// <reference types="vite/client" />

// Variáveis de ambiente expostas ao frontend (prefixo VITE_).
interface ImportMetaEnv {
  readonly VITE_API_BASE_URL?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
