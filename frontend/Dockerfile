FROM node:18-alpine as build

WORKDIR /app

COPY vite.config.ts tsconfig.json ./
COPY package*.json ./
RUN npm install

COPY . .
ENV VITE_API_BASE_URL=http://localhost:8000
RUN npm run build

FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
