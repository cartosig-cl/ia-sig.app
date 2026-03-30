# Exportador KMZ/KML con Leyenda Embebida

Plugin para QGIS 4 que exporta capas vectoriales a formatos KMZ y KML con leyenda embebida para visualización en Google Earth Pro.

## Características

- Exportación a formatos KML y KMZ
- Leyenda embebida que se muestra automáticamente en Google Earth Pro
- Soporte para múltiples tipos de geometrías (puntos, líneas, polígonos)
- Preservación de estilos y simbología de QGIS
- Interfaz gráfica intuitiva

## Instalación

1. Copie la carpeta `kmz_kml_exporter` en el directorio de plugins de QGIS:
   - Windows: `C:\Users\[Usuario]\AppData\Roaming\QGIS\QGIS3\profiles\default\python\plugins\`
   
2. Active el plugin desde QGIS:
   - Menú `Complementos` → `Administrar e instalar complementos`
   - Pestaña `Instalados`
   - Marque la casilla `Exportador KMZ/KML con Leyenda`

## Uso

1. Seleccione la capa vectorial que desea exportar en el panel de capas
2. Vaya al menú `Complementos` → `Exportar KMZ/KML` → `Exportar con Leyenda`
3. Configure las opciones de exportación:
   - Formato de salida (KML o KMZ)
   - Ruta de destino
   - Opciones de leyenda
4. Haga clic en `Exportar`

## Requisitos

- QGIS 4.x
- Python 3.x
- Windows 10/11

## Autor

Desarrollado para OpenCode

## Licencia

GPL v2 o posterior
