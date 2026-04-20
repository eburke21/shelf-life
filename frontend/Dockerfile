# Production image for the React frontend.
# Stage 1 builds the Vite bundle; stage 2 serves the static dist with `serve`.
# This is NOT the Vite dev server — for hot-reload dev, run `npm run dev` locally.

FROM node:20-alpine AS builder

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY . .
RUN npm run build

# Serve the built bundle with a lightweight static server.
# Listens on conventional HTTP port 80 inside the container; docker-compose
# maps host port 5173 -> container port 80 so localhost:5173 still works.
FROM node:20-alpine

WORKDIR /app

RUN npm install -g serve@14

COPY --from=builder /app/dist ./dist

EXPOSE 80

# -s enables SPA fallback so React Router routes resolve to index.html.
CMD ["serve", "dist", "-l", "80", "-s"]
