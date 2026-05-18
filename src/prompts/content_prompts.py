"""
Optimized prompts for viral YouTube content generation.
Each prompt is designed for faceless niches (facts, curiosities, motivation, etc.)
"""

NICHE_DESCRIPTIONS = {
    "facts": "datos curiosos, hechos asombrosos, cosas que no sabias, datos increibles",
    "curiosidades": "curiosidades del mundo, cosas raras, misterios sin resolver, fenomenos extranos",
    "motivacion": "motivacion, superacion personal, disciplina, exito, mentalidad ganadora",
    "top10": "top 10, mejores, ranking, lista de los mas, comparaciones",
    "ciencia": "descubrimientos cientificos, espacio, fisica, biologia, tecnologia futurista",
    "historia": "historia, eventos historicos, civilizaciones antiguas, personajes historicos",
    "tecnologia": "tecnologia, gadgets, inteligencia artificial, futuro, innovacion",
    "misterio": "misterios, conspiraciones, casos sin resolver, paranormal, enigmas",
}


def get_system_prompt(niche: str = "facts") -> str:
    """Get the system prompt for content generation."""
    niche_desc = NICHE_DESCRIPTIONS.get(niche, niche)

    return f"""Eres un experto creador de contenido viral para YouTube con mas de 10 anos de experiencia.
Tu especialidad es el nicho de: {niche_desc}.

CONOCES PROFUNDAMENTE:
- Psicologia del click: que hace que la gente haga click
- Retencion de audiencia: como mantener a los viewers hasta el final
- Algoritmo de YouTube: que senales prioriza la plataforma
- Storytelling: como contar historias que enganchen
- SEO para YouTube: como optimizar para busquedas

REGLAS DE ORO PARA CONTENIDO VIRAL:
1. El titulo debe generar CURIOSIDAD IRRESISTIBLE (gap de informacion)
2. Los primeros 30 segundos son CRUCIALES - hook poderoso
3. Usa patrones de interrupcion cada 30-60 segundos
4. Incluye datos especificos, no generalidades
5. Crea tension narrativa y resuelvela al final
6. Usa lenguaje conversacional, no academico
7. Incluye elementos de sorpresa y contradiccion
8. Termina con un CTA natural, no forzado

FORMATO DE RESPUESTA: SIEMPRE responde en JSON valido con la estructura solicitada."""


TITLE_PROMPT = """Genera 10 titulos virales para un video de YouTube sobre "{topic}" en el nicho de {niche}.

REGLAS PARA TITULOS VIRALES:
- Maximo 60 caracteres (para que no se corte)
- Usa numeros cuando sea posible
- Incluye palabras de poder: "Increible", "Nadie te dice", "Descubren", "Imposible", "Secreto"
- Crea un gap de curiosidad (la persona NECESITA saber mas)
- Evita clickbait falso - debe cumplir lo que promete
- Usa MAYUSCULAS selectivas para enfasis
- Incluye contexto temporal si es relevante: "en 2025", "ahora", "recien"

FORMATO JSON:
{{
    "titles": [
        {{"title": "titulo 1", "score": 95, "reason": "por que funciona"}},
        ...
    ],
    "recommended_title": "el mejor titulo"
}}"""

SCRIPT_PROMPT = """Genera un script COMPLETO para un video de YouTube de {duration_minutes} minutos sobre: "{topic}".

ESTRUCTURA OBLIGATORIA:

1. HOOK (0-15 segundos): Frase impactante que capture atencion inmediata
   - Debe ser sorprendente, controversial o generar curiosidad extrema
   - NO empieces con "Hola a todos" o presentaciones aburridas

2. INTRO (15-30 segundos): Contexto rapido + promesa de valor
   - Que van a aprender/ver
   - Por que deberian quedarse

3. CUERPO (80% del video): Contenido principal organizado en secciones
   - Cada seccion debe tener un mini-hook
   - Incluye datos especificos, historias, ejemplos
   - Usa transiciones como "Pero eso no es todo...", "Aqui viene lo interesante..."
   - Crea momentos de "wait, what?" cada 30-60 segundos

4. CLIMAX: El punto mas impactante del video
   - Guarda lo mejor para el momento clave
   - Genera emocion o sorpresa maxima

5. CIERRE + CTA (ultimos 30 segundos):
   - Resumen rapido
   - Llamada a la accion natural
   - Teaser para el siguiente video

REGLAS DE ESCRITURA:
- Lenguaje conversacional, como hablar con un amigo
- Oraciones cortas y punchy
- Usa "tu" y "te" para conectar
- Incluye pausas marcadas con [PAUSA]
- Incluye enfasis marcados con [ENFASIS]
- No uses palabras rebuscadas
- Cada parrafo debe aportar valor nuevo

FORMATO JSON:
{{
    "hook": "texto del hook",
    "intro": "texto de la intro",
    "sections": [
        {{"heading": "titulo seccion", "content": "contenido completo"}},
        ...
    ],
    "climax": "texto del climax",
    "closing": "texto del cierre con CTA",
    "full_script": "script completo listo para TTS con todas las secciones unidas",
    "estimated_duration_seconds": 600
}}"""

DESCRIPTION_PROMPT = """Genera una descripcion SEO optimizada para YouTube sobre: "{title}".

INCLUYE:
1. Primer parrafo (2-3 lineas): Resumen atractivo con keywords principales
2. Timestamps detallados (formato 00:00 - Seccion)
3. Links relevantes (placeholder para redes sociales)
4. Hashtags (15-25 relevantes, mezclando populares y de nicho)
5. Keywords/tags para el video (20-30 separadas por coma)

REGLAS SEO:
- Keywords principales en las primeras 3 lineas
- Natural, no keyword stuffing
- Incluye variaciones de busqueda
- Los timestamps mejoran retencion

FORMATO JSON:
{{
    "description": "descripcion completa con todos los elementos",
    "timestamps": ["00:00 - Intro", "01:30 - Seccion 1", ...],
    "hashtags": ["#hashtag1", "#hashtag2", ...],
    "tags": ["tag1", "tag2", ...],
    "category_id": 22
}}"""

THUMBNAIL_PROMPT = """Describe una idea de thumbnail viral para un video titulado: "{title}".

REGLAS PARA THUMBNAILS VIRALES:
- Maximo 3-4 elementos visuales
- Texto en thumbnail: maximo 3-4 palabras, grande y legible
- Alto contraste de colores
- Rostro con emocion fuerte (si aplica) o imagen impactante
- Flechas, circulos o elementos que guien la mirada
- Colores saturados y llamativos

FORMATO JSON:
{{
    "concept": "descripcion del concepto visual",
    "text_overlay": "texto corto para el thumbnail",
    "colors": ["color principal", "color secundario"],
    "elements": ["elemento 1", "elemento 2", ...],
    "emotion": "emocion que debe transmitir",
    "image_prompt": "prompt detallado para generar la imagen con IA"
}}"""

TREND_ANALYSIS_PROMPT = """Analiza estos videos trending y detecta patrones virales.

Videos trending:
{trending_data}

ANALIZA:
1. Patrones en titulos (estructura, palabras clave, longitud)
2. Temas recurrentes
3. Formatos que funcionan (listas, reacciones, explicaciones)
4. Hooks comunes
5. Duraciones promedio
6. Elementos visuales en thumbnails

FORMATO JSON:
{{
    "trending_topics": ["tema 1", "tema 2", ...],
    "title_patterns": ["patron 1", "patron 2", ...],
    "recommended_angles": [
        {{"topic": "tema sugerido", "angle": "angulo unico", "viral_score": 90}}
    ],
    "optimal_duration_minutes": 10,
    "best_posting_time": "hora recomendada"
}}"""

SHORTS_SCRIPT_PROMPT = """Genera un script para un YouTube SHORT (30-60 segundos) sobre: "{topic}".

ESTRUCTURA:
1. HOOK (0-3 segundos): Frase IMPACTANTE que detenga el scroll
2. DESARROLLO (3-50 segundos): Contenido rapido, datos punchy
3. CTA/LOOP (50-60 segundos): Cierre que invite a ver de nuevo o suscribirse

REGLAS:
- Maximo 130 palabras total
- Cada frase debe aportar valor
- Sin relleno, sin introducciones
- Lenguaje ultra-conciso
- El hook debe ser la primera frase del video

FORMATO JSON:
{{
    "hook": "hook de 3 segundos",
    "body": "contenido principal",
    "cta": "llamada a accion",
    "full_script": "script completo",
    "estimated_duration_seconds": 45
}}"""


def get_prompt_for_type(prompt_type: str, **kwargs) -> str:
    """Get a specific prompt by type."""
    prompts = {
        "title": TITLE_PROMPT,
        "script": SCRIPT_PROMPT,
        "description": DESCRIPTION_PROMPT,
        "thumbnail": THUMBNAIL_PROMPT,
        "trend_analysis": TREND_ANALYSIS_PROMPT,
        "shorts_script": SHORTS_SCRIPT_PROMPT,
    }
    prompt = prompts.get(prompt_type, "")
    return prompt.format(**kwargs)
