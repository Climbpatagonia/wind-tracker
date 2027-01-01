# WindTrack Sur

Pronóstico web de viento y mareas para spots de Tierra del Fuego.

## Funcionalidad

- Pronóstico horario de Open-Meteo.
- Las condiciones favorables de navegación requieren superar el mínimo de viento configurado y mantener tanto el viento como las rachas por debajo de 27 kn.
- Observaciones reales desde EARG en Río Grande y METAR SAWH en Ushuaia, actualizado automáticamente cada 15 minutos cuando hay un reporte nuevo.
- Ajuste de sesgo del pronóstico usando observaciones EARG recientes para temperatura, sensación térmica, viento y rachas. En Río Grande, la página consulta EARG cada cinco minutos y conserva como máximo una muestra por hora/modelo; el ajuste se activa con 100 muestras repartidas en al menos 14 días.
- El historial de aprendizaje se guarda localmente en el navegador y no se comparte entre dispositivos ni visitantes.
- Mareas aproximadas de Río Grande (también Cabo Domingo) y Ushuaia generadas desde [Open-Meteo Marine API](https://open-meteo.com/en/docs/marine-weather-api). Los extremos se refinan mediante interpolación parabólica entre muestras horarias y se ajustan a una referencia vertical local estimada por estación; las horas y alturas pueden variar y no son aptas para navegación costera.
- Selección de ubicación y modelo meteorológico, incluida la ubicación GPS para el pronóstico y los datos de mareas de la estación cercana cuando está disponible.
- Enlaces a Windguru para el pronóstico general y, al elegir Río Grande, la estación de viento real medida.
- Mapa de viento a pantalla completa con Leaflet, capas calle/satélite, ubicación GPS y botones para alternar entre el pronóstico espacial Open-Meteo y un campo uniforme basado en la medición puntual EARG, con partículas animadas.
- Registro de recorridos mediante GPS.
- Modo de pantalla bloqueada para uso sobre el agua.

## Publicación

El sitio se publica desde `main` con GitHub Pages. Un workflow actualiza los datos de mareas varias veces al día y solicita una nueva publicación.
Otro workflow consulta SAWH cada 15 minutos y actualiza `metar.json` y la publicación cuando llega un reporte nuevo.

No requiere compilación ni instalación de dependencias.
