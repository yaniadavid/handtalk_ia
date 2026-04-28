FROM node:18-alpine

# Establecer el directorio de trabajo
WORKDIR /app

# Copiar archivos de dependencias
COPY package.json package-lock.json* ./

# Instalar dependencias
RUN npm install

# Copiar el código fuente
COPY . .

# Exponer el puerto de Vite (si usan dev mode local, usa 5173)
EXPOSE 5173

# Comando para correr en modo desarrollo
CMD ["npm", "run", "dev", "--", "--host"]