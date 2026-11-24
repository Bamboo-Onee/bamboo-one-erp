# ==============================================================================
# FRONTEND DOCKERFILE - REACT + TYPESCRIPT + VITE
# ==============================================================================
FROM node:20-alpine AS development

WORKDIR /app

COPY package*.json ./
# Usa npm ci quando houver package-lock.json (instalação determinística);
# cai para npm install se o lock faltar ou estiver dessincronizado.
RUN if [ -f package-lock.json ]; then \
      npm ci --no-audit --no-fund --fetch-retries=5 --fetch-retry-mintimeout=20000 --fetch-retry-maxtimeout=120000 || \
      npm install --no-audit --no-fund --fetch-retries=5 --fetch-retry-mintimeout=20000 --fetch-retry-maxtimeout=120000; \
    else \
      npm install --no-audit --no-fund --fetch-retries=5 --fetch-retry-mintimeout=20000 --fetch-retry-maxtimeout=120000; \
    fi

COPY . .

EXPOSE 5173

# Healthcheck: o dev server do Vite precisa responder na 5173.
HEALTHCHECK --interval=10s --timeout=5s --retries=10 --start-period=40s \
  CMD wget -qO- http://127.0.0.1:5173 >/dev/null 2>&1 || exit 1

CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]
