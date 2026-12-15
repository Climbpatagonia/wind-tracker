# WindTrack Sur

Pronóstico web de viento y mareas para spots de Tierra del Fuego.

## Funcionalidad

- Pronóstico horario de Open-Meteo.
- Observaciones reales desde EARG en Río Grande y METAR SAWH en Ushuaia, actualizado automáticamente cada 15 minutos cuando hay un reporte nuevo.
- Ajuste de sesgo del pronóstico usando observaciones EARG recientes para temperatura, sensación térmica, viento y rachas. En Río Grande, la página consulta EARG cada cinco minutos y conserva como máximo una muestra por hora/modelo; el ajuste se activa con 100 muestras repartidas en al menos 14 días.
- El historial de aprendizaje se guarda localmente en el navegador y no se comparte entre dispositivos ni visitantes.
- Mareas aproximadas de Río Grande (también Cabo Domingo) y Ushuaia generadas desde [Open-Meteo Marine API](https://open-meteo.com/en/docs/marine-weather-api). Los datos horarios se ajustan a una referencia vertical local estimada por estación; las horas y alturas pueden variar y no son aptas para navegación costera.
- Selección de ubicación y modelo meteorológico, incluida la ubicación GPS para el pronóstico y los datos de mareas de la estación cercana cuando está disponible.
- Enlaces a Windguru para el pronóstico general y, al elegir Río Grande, la estación de viento real medida.
- Mapa de viento a pantalla completa con Leaflet, capas calle/satélite, ubicación GPS y una capa de intensidad interpolada desde una cuadrícula de pronósticos Open-Meteo con partículas animadas.
- Registro de recorridos mediante GPS e importación de actividades Garmin en formato FIT, con ruta e historial local de métricas y recorridos.
- Modo de pantalla bloqueada para uso sobre el agua.

Las actividades FIT importadas y las sesiones GPS detenidas se guardan en IndexedDB en el navegador. El historial es local a ese dispositivo y no se sincroniza con Garmin Connect ni con un servidor. Las actividades se pueden volver a abrir o eliminar desde sus pantallas. El lector FIT se carga desde el CDN de jsDelivr.

## Publicación

El sitio se publica desde `main` con GitHub Pages. Un workflow actualiza los datos de mareas varias veces al día y solicita una nueva publicación.
Otro workflow consulta SAWH cada 15 minutos y actualiza `metar.json` y la publicación cuando llega un reporte nuevo.

No requiere compilación ni instalación de dependencias.
