# Багатоетапний Dockerfile для фронтенду Chess Hub (React + Vite + Nginx)

# Базовий етап із Node.js 22 LTS (відповідає вимогам Vite 8)
FROM node:22-alpine AS base
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci

# Опціональний етап для розробки з Vite dev-сервером
FROM base AS dev
COPY . .
EXPOSE 5173
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]

# Етап збірки production-бандлу SPA
FROM base AS builder
ARG VITE_API_URL=/api/v1
ENV VITE_API_URL=$VITE_API_URL
COPY . .
RUN npm run build

# Фінальний production-образ на базі Nginx для роздачі статики та reverse proxy
FROM nginx:1.27-alpine AS production
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=builder /app/dist /usr/share/nginx/html
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
