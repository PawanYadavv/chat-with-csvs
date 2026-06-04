# Frontend image: build the React app, then serve the static files with nginx.
# Multi-stage keeps the final image tiny (no Node runtime shipped).

# --- Stage 1: build ---
FROM node:20-alpine AS build
WORKDIR /app

# Install deps first (cached unless package files change).
COPY package*.json ./
RUN npm install

# The backend URL is baked in at BUILD time (Vite inlines VITE_* vars).
# The browser calls the backend, so this points at the host's published port.
ARG VITE_API_URL=http://localhost:8000
ENV VITE_API_URL=$VITE_API_URL

COPY . .
RUN npm run build

# --- Stage 2: serve ---
FROM nginx:alpine
# Copy the built static site into nginx's web root.
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
