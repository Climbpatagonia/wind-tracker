# WindTrack Sur

Pronóstico web de viento y mareas para spots de Tierra del Fuego.

## Funcionalidad

- Pronóstico horario de Open-Meteo.
- Observación de viento en Río Grande desde la estación EARG.
- Ajuste de sesgo del pronóstico usando observaciones EARG recientes para temperatura, sensación térmica, viento y rachas. En Río Grande, la página consulta EARG cada cinco minutos y conserva como máximo una muestra por hora/modelo; el ajuste se activa con 100 muestras repartidas en al menos 14 días.
- El historial de aprendizaje se guarda localmente en el navegador y no se comparte entre dispositivos ni visitantes.
- Mareas de Río Grande actualizadas a diario desde [Tabla de mareas](https://tablademareas.com/ar/tierra-del-fuego/rio-grande); la curva interpola entre las pleamares y bajamares publicadas.
- Selección de ubicación y modelo meteorológico.
- Mapa con Leaflet/OpenStreetMap.
- Registro de recorridos mediante GPS.
- Modo de pantalla bloqueada para uso sobre el agua.

## Publicación

El sitio se publica desde `main` con GitHub Pages. Un workflow actualiza los datos de mareas a diario y solicita una nueva publicación.

No requiere compilación ni instalación de dependencias.
