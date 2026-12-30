# mensaje-diario-contenido

Banco de contenido en línea de la app **Mensaje Diario** (segunda capa del plan de contenido).
La app trae un año completo dentro de ella; aquí está lo que se suma con el tiempo. La app baja un
paquete por mes, lo guarda y lo usa sin internet el resto del mes.

Se publica gratis con GitHub Pages en `https://gioserden.github.io/mensaje-diario-contenido/`.

## Archivos

- `v1/indice.json`: los meses disponibles y la fecha de la última actualización.
- `v1/mes-MM.json`: para cada día del mes, hasta 40 hechos de "Un día como hoy" y, en `tambien-hoy`,
  nacimientos, santoral y feriados del mundo.

## Cómo se actualiza

La tarea **Actualizar paquetes** (`.github/workflows/actualizar.yml`) corre sola el día 20 de cada mes:
baja de Wikipedia los días del mes siguiente y rearma su paquete. También se puede lanzar a mano desde
la pestaña Actions, indicando los meses.

Si GitHub Pages dejara de servir estos archivos, se pueden subir tal cual a otro servicio gratuito; la
app solo necesita cambiar la dirección en `apps/mensaje-diario/marca.json` (`bancoUrl`).

## Licencias

El contenido que viene de Wikipedia en español se distribuye bajo
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.es), con enlace a cada artículo.
