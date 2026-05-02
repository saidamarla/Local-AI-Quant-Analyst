FROM node:20-alpine

WORKDIR /app

# Copy package files
COPY package*.json ./

# Install dependencies
RUN npm install

# Copy application
COPY . .

# Build the application
RUN npm run build

# Serve with a simple HTTP server
FROM node:20-alpine
WORKDIR /app
RUN npm install -g serve
COPY --from=0 /app/dist ./dist
COPY serve.json .

EXPOSE 3000

CMD ["serve", "-c", "/app/serve.json", "-s", "dist", "-l", "3000"]
