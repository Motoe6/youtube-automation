# Guia de Despliegue Paso a Paso - VPS 24/7

Esta guia cubre el despliegue completo del sistema en un VPS para que corra 24/7.

## Paso 1: Elegir y Configurar el VPS

### Opciones recomendadas (2026):

| Proveedor | Plan | Precio/mes | RAM | CPU |
|-----------|------|------------|-----|-----|
| Hetzner | CX22 | ~$4 | 2GB | 2 vCPU |
| DigitalOcean | Basic | $6 | 1GB | 1 vCPU |
| Vultr | Cloud | $6 | 1GB | 1 vCPU |
| AWS | t3.small | ~$15 | 2GB | 2 vCPU |

**Recomendacion**: Hetzner CX22 o superior (mejor precio/rendimiento).

### Requisitos minimos:
- 2GB RAM (4GB recomendado para generacion de video)
- 2 vCPU
- 20GB SSD
- Ubuntu 22.04 o 24.04

## Paso 2: Configurar el Servidor

```bash
# Conectar al servidor
ssh root@TU_IP

# Actualizar sistema
apt update && apt upgrade -y

# Crear usuario no-root
adduser deploy
usermod -aG sudo deploy
usermod -aG docker deploy 2>/dev/null

# Configurar SSH keys (recomendado)
su - deploy
mkdir -p ~/.ssh
chmod 700 ~/.ssh
# Agregar tu public key a ~/.ssh/authorized_keys

# Instalar dependencias del sistema
sudo apt install -y \
    curl \
    git \
    ffmpeg \
    fonts-dejavu-core \
    fontconfig \
    python3 \
    python3-pip \
    python3-venv
```

## Paso 3: Instalar Docker

```bash
# Instalar Docker
curl -fsSL https://get.docker.com | sudo sh

# Agregar usuario al grupo docker
sudo usermod -aG docker deploy

# Verificar instalacion
docker --version
docker compose version
```

## Paso 4: Preparar la Aplicacion

```bash
# Crear directorio
sudo mkdir -p /opt/youtube-automation
sudo chown deploy:deploy /opt/youtube-automation

# Subir archivos (desde tu maquina local)
# Opcion A: SCP
scp -r /ruta/local/youtube-automation/* deploy@TU_IP:/opt/youtube-automation/

# Opcion B: Git
ssh deploy@TU_IP
cd /opt/youtube-automation
git clone https://github.com/TU_USER/youtube-automation.git .
```

## Paso 5: Configurar Variables de Entorno

```bash
cd /opt/youtube-automation

# Copiar template
cp .env.example .env

# Editar con tus API keys
nano .env
```

Configuracion minima requerida:
```env
# YouTube
YOUTUBE_API_KEY=AIzaSy...
YOUTUBE_CLIENT_ID=123...apps.googleusercontent.com
YOUTUBE_CLIENT_SECRET=GOCSPX-...

# LLM (elige uno)
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-proj-...

# TTS (ElevenLabs o usa fallback gratis)
ELEVENLABS_API_KEY=xi...

# Telegram (opcional pero recomendado)
TELEGRAM_BOT_TOKEN=123456:ABC...
TELEGRAM_CHAT_ID=123456789

# Configuracion basica
NICHE=facts
VIDEO_TYPE=long
SCHEDULE_INTERVAL_HOURS=24
MAX_VIDEOS_PER_DAY=2
```

## Paso 6: Autenticar YouTube

### Opcion A: Con navegador (maquina local)

```bash
# En tu maquina local
python main.py auth
# Se abre navegador, autoriza, se genera el token

# Copiar token al servidor
scp data/credentials/youtube_token.json deploy@TU_IP:/opt/youtube-automation/data/credentials/
```

### Opcion B: Sin navegador (servidor)

1. En Google Cloud Console, agrega la IP del servidor a "Authorized redirect URIs":
   - `http://TU_IP:8080/`

2. En el servidor:
```bash
# Crear tunel SSH desde tu maquina local
ssh -L 8080:localhost:8080 deploy@TU_IP

# En otra terminal del servidor
cd /opt/youtube-automation
docker-compose run --rm -p 8080:8080 youtube-automation python main.py auth
```

3. Abre `http://localhost:8080` en tu navegador y autoriza.

## Paso 7: Ejecutar con Docker

```bash
cd /opt/youtube-automation

# Construir imagen
docker compose build

# Ejecutar
docker compose up -d

# Ver logs
docker compose logs -f

# Ver estado
docker compose ps
```

## Paso 8: Verificar Funcionamiento

```bash
# Ver logs de la aplicacion
docker compose logs --tail=50

# Ejecutar comando de prueba
docker compose exec youtube-automation python main.py status

# Ver tendencias
docker compose exec youtube-automation python main.py trends

# Ejecutar ciclo manual de prueba
docker compose exec youtube-automation python main.py run -t "datos curiosos" --manual
```

## Paso 9: Configurar Monitoreo

### Logs automaticos

```bash
# Ver logs en tiempo real
docker compose logs -f

# Logs de la aplicacion (dentro del contenedor)
docker compose exec youtube-automation tail -f data/logs/automation.log
```

### Health check

El sistema incluye health check automatico. Para verificar:

```bash
docker inspect --format='{{.State.Health.Status}}' youtube-automation
```

### Alertas por Telegram

Configura Telegram en `.env` y recibiras alertas automaticas de:
- Video subido exitosamente
- Errores en el pipeline
- Reporte diario de estado

## Paso 10: Mantenimiento

### Actualizar la aplicacion

```bash
cd /opt/youtube-automation

# Pull nuevos cambios
git pull

# Reconstruir y reiniciar
docker compose down
docker compose build
docker compose up -d
```

### Backup de datos

```bash
# Backup de base de datos y credenciales
tar czf youtube-backup-$(date +%Y%m%d).tar.gz \
    data/db/ \
    data/credentials/ \
    .env

# Copiar a tu maquina
scp deploy@TU_IP:/opt/youtube-automation/youtube-backup-*.tar.gz ./
```

### Limpiar espacio

```bash
# Limpiar logs antiguos
docker compose exec youtube-automation find data/logs -name "*.zip" -mtime +30 -delete

# Limpiar Docker
docker system prune -f
```

### Reiniciar servicio

```bash
docker compose restart
```

## Troubleshooting

### El contenedor no inicia
```bash
# Ver logs
docker compose logs

# Verificar .env
docker compose exec youtube-automation env | grep YOUTUBE
```

### Error de memoria
```bash
# Aumentar swap
sudo fallocate -l 2G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
```

### YouTube API quota exceeded
- Revisa tu cuota en Google Cloud Console
- Reduce `MAX_VIDEOS_PER_DAY`
- Aumenta `SCHEDULE_INTERVAL_HOURS`

### TTS falla
- Verifica API key de ElevenLabs
- El sistema usa Edge-TTS automaticamente como fallback

## Costos Estimados Mensuales

| Servicio | Costo |
|----------|-------|
| VPS (Hetzner CX22) | $4 |
| OpenAI (GPT-4o, ~100 videos) | $10-20 |
| ElevenLabs (~100 videos) | $5-22 |
| YouTube API | Gratis (10,000 units/dia) |
| **Total** | **$19-46/mes** |

### Opcion economica (solo free tier):
- VPS: $4
- Groq (LLM gratis): $0
- Edge-TTS (TTS gratis): $0
- **Total: $4/mes**
