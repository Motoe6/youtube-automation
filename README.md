# YouTube Viral Content Automation System

Sistema automatizado 24/7 para generar contenido viral para YouTube. Monitorea tendencias, genera contenido con IA, crea videos completos y los sube automaticamente.

## Caracteristicas

- **Monitoreo de tendencias**: Analiza videos trending en YouTube por region y categoria
- **Generacion de contenido con IA**: Titulos virales, scripts con storytelling, descripciones SEO
- **Creacion automatica de videos**: TTS (ElevenLabs/Edge-TTS), visuals, subtitulos, transiciones
- **Subida automatica**: YouTube Data API v3 con OAuth2
- **Programacion**: Ejecucion automatica cada X horas
- **Notificaciones**: Alertas por Telegram
- **Anti-ban**: Delays aleatorios, limites diarios, rate limiting

## Estructura del Proyecto

```
youtube-automation/
├── main.py                      # Entry point CLI
├── .env.example                 # Template de configuracion
├── requirements.txt             # Dependencias Python
├── Dockerfile                   # Docker image
├── docker-compose.yml           # Docker compose
├── src/
│   ├── config.py                # Configuracion central
│   ├── core/
│   │   ├── database.py          # SQLite database
│   │   ├── orchestrator.py      # Pipeline orchestrator
│   │   └── scheduler.py         # APScheduler
│   ├── agents/
│   │   └── content_generator.py # LLM content generation
│   ├── services/
│   │   ├── llm_service.py       # Multi-provider LLM
│   │   ├── trend_monitor.py     # YouTube trends
│   │   ├── tts_service.py       # Text-to-Speech
│   │   ├── video_creator.py     # Video assembly
│   │   ├── youtube_uploader.py  # YouTube API
│   │   └── notification.py      # Telegram alerts
│   ├── prompts/
│   │   └── content_prompts.py   # LLM prompts
│   └── utils/
│       ├── safety.py            # Anti-ban measures
│       └── helpers.py           # Utility functions
└── data/                        # Runtime data (auto-created)
    ├── videos/
    ├── audio/
    ├── images/
    ├── thumbnails/
    ├── logs/
    ├── db/
    └── temp/
```

## Instalacion Rapida

### Opcion 1: Docker (Recomendado)

```bash
# 1. Clonar/copiar el proyecto
cd youtube-automation

# 2. Configurar variables de entorno
cp .env.example .env
# Editar .env con tus API keys

# 3. Construir y ejecutar
docker-compose up -d

# 4. Ver logs
docker-compose logs -f
```

### Opcion 2: Instalacion directa

```bash
# 1. Crear entorno virtual
python -m venv venv
source venv/bin/activate  # Linux/Mac
# o: venv\Scripts\activate  # Windows

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Instalar FFmpeg
# Ubuntu/Debian:
sudo apt-get install ffmpeg
# macOS:
brew install ffmpeg
# Windows: descargar de https://ffmpeg.org/download.html

# 4. Configurar
cp .env.example .env
# Editar .env

# 5. Ejecutar
python main.py start
```

## Configuracion de APIs

### 1. YouTube Data API v3

1. Ve a [Google Cloud Console](https://console.cloud.google.com/)
2. Crea un nuevo proyecto o selecciona uno existente
3. Habilita la **YouTube Data API v3**
4. Crea credenciales:
   - **API Key**: Para leer tendencias
   - **OAuth 2.0 Client ID**: Para subir videos
     - Tipo: Desktop app
     - Descarga el JSON
5. Configura en `.env`:
   ```
   YOUTUBE_API_KEY=tu_api_key
   YOUTUBE_CLIENT_ID=tu_client_id
   YOUTUBE_CLIENT_SECRET=tu_client_secret
   ```

### 2. LLM Provider (elige uno)

**OpenAI (GPT-4o):**
```
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o
```

**Anthropic (Claude):**
```
LLM_PROVIDER=anthropic
ANTHROPIC_API_KEY=sk-ant-...
ANTHROPIC_MODEL=claude-sonnet-4-20250514
```

**Groq (gratis con limite):**
```
LLM_PROVIDER=groq
GROQ_API_KEY=gsk_...
GROQ_MODEL=llama-3.3-70b-versatile
```

### 3. Text-to-Speech

**ElevenLabs (recomendado):**
```
ELEVENLABS_API_KEY=xi_...
ELEVENLABS_VOICE_ID=EXAVITQu4vr4xnSDxMaL
```

**Edge-TTS (gratis, fallback automatico):**
No requiere API key, se usa automaticamente si ElevenLabs no esta configurado.

### 4. Telegram (notificaciones)

1. Crea un bot con [@BotFather](https://t.me/botfather)
2. Obtén el token del bot
3. Obtén tu chat ID (envia mensaje a [@userinfobot](https://t.me/userinfobot))
4. Configura:
   ```
   TELEGRAM_BOT_TOKEN=123456:ABC-DEF...
   TELEGRAM_CHAT_ID=123456789
   ```

### 5. OAuth2 para YouTube (primer uso)

```bash
# Ejecutar flujo de autenticacion
python main.py auth
```

Se abrira un navegador. Autoriza la aplicacion y se guardara el token automaticamente.

**Para servidores sin navegador:**
1. Ejecuta `python main.py auth` en tu maquina local
2. Copia el archivo `data/credentials/youtube_token.json` al servidor

## Uso

### Comandos CLI

```bash
# Iniciar automatizacion continua
python main.py start

# Ejecutar un ciclo manual
python main.py run --topic "datos curiosos del espacio"

# Modo manual con inputs custom
python main.py manual -t "top 10 inventos" --title "10 Inventos Que Cambiaron el Mundo"

# Solo generar contenido (sin subir)
python main.py generate -t "misterios del oceano"

# Ver tendencias actuales
python main.py trends

# Ver estado del sistema
python main.py status

# Ver configuracion
python main.py config
```

### Modo Automatico

El sistema ejecuta automaticamente:
- **Ciclo de contenido**: Cada X horas (configurable)
- **Monitoreo de tendencias**: Cada 6 horas
- **Reporte diario**: 8 PM
- **Limpieza de datos**: Domingos 3 AM

## Despliegue en VPS

### DigitalOcean / Hetzner / AWS

```bash
# 1. Conectar al servidor
ssh root@tu-servidor

# 2. Instalar Docker
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER

# 3. Instalar Docker Compose
sudo apt-get install docker-compose-plugin

# 4. Subir el proyecto
scp -r youtube-automation/ root@tu-servidor:/opt/

# 5. Configurar
ssh root@tu-servidor
cd /opt/youtube-automation
cp .env.example .env
nano .env  # Editar API keys

# 6. Ejecutar
docker-compose up -d

# 7. Ver logs
docker-compose logs -f

# 8. Autenticar YouTube (primera vez)
docker-compose exec youtube-automation python main.py auth
```

### Systemd (sin Docker)

```bash
# Crear servicio
sudo nano /etc/systemd/system/youtube-automation.service
```

```ini
[Unit]
Description=YouTube Content Automation
After=network.target

[Service]
Type=simple
User=ubuntu
WorkingDirectory=/opt/youtube-automation
Environment=PATH=/opt/youtube-automation/venv/bin
ExecStart=/opt/youtube-automation/venv/bin/python main.py start
Restart=always
RestartSec=30

[Install]
WantedBy=multi-user.target
```

```bash
# Activar servicio
sudo systemctl daemon-reload
sudo systemctl enable youtube-automation
sudo systemctl start youtube-automation
sudo systemctl status youtube-automation
```

## Anti-Ban y Seguridad

El sistema incluye multiples capas de proteccion:

1. **Limite diario**: Maximo X videos por dia (configurable)
2. **Delays aleatorios**: Entre 30-120 minutos entre uploads
3. **Rate limiting**: Respeta limites de la API de YouTube
4. **Exponential backoff**: Reintentos inteligentes ante errores
5. **Horarios optimos**: Sube en horarios de mayor engagement
6. **Contenido unico**: Cada video es generado desde cero

## Nichos Soportados

- `facts` - Datos curiosos
- `curiosidades` - Curiosidades del mundo
- `motivacion` - Motivacion y superacion
- `top10` - Listas y rankings
- `ciencia` - Descubrimientos cientificos
- `historia` - Eventos historicos
- `tecnologia` - Tecnologia e innovacion
- `misterio` - Misterios y enigmas

## Solucion de Problemas

### Error de autenticacion YouTube
```bash
# Borrar token y re-autenticar
rm data/credentials/youtube_token.json
python main.py auth
```

### Error de FFmpeg
```bash
# Verificar instalacion
ffmpeg -version

# Instalar en Ubuntu
sudo apt-get install ffmpeg
```

### Error de LLM
- Verificar API key en `.env`
- Verificar que el provider esta correctamente configurado
- Revisar logs: `data/logs/automation.log`

### Videos no se suben
- Verificar limite diario: `python main.py status`
- Verificar cuota de YouTube API en Google Cloud Console
- Revisar logs para errores especificos

## Licencia

Uso personal. Respeta los Terminos de Servicio de YouTube.
