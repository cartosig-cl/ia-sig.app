# -*- coding: utf-8 -*-
"""
/***************************************************************************
 KmlKmzExporterDialog
                                 A QGIS plugin
 Dialog para exportar capas vectoriales a formatos KMZ y KML con leyenda embebida
                              -------------------
        begin                : 2024-01-01
        git sha              : $Format:%H$
        copyright            : (C) 2024 by OpenCode
        email                : opencode@example.com
 ***************************************************************************/

/***************************************************************************
 *                                                                         *
 *   This program is free software; you can redistribute it and/or modify  *
 *   it under the terms of the GNU General Public License as published by  *
 *   the Free Software Foundation; either version 2 of the License, or     *
 *   (at your option) any later version.                                   *
 *                                                                         *
 ***************************************************************************/
"""

import os
import sys
from qgis.PyQt import uic
from qgis.PyQt import QtWidgets
from qgis.PyQt.QtCore import Qt, QSettings
from qgis.PyQt.QtWidgets import QMessageBox, QFileDialog
from qgis.core import (
    QgsProject,
    QgsVectorLayer,
    QgsCoordinateReferenceSystem,
    QgsCoordinateTransform,
    QgsFeature,
    QgsGeometry,
    QgsWkbTypes,
    QgsSymbolLayerUtils,
    QgsRendererCategory,
    QgsCategorizedSymbolRenderer,
    QgsSingleSymbolRenderer,
    QgsSimpleMarkerSymbolLayer,
    QgsSimpleLineSymbolLayer,
    QgsSimpleFillSymbolLayer,
    QgsSvgMarkerSymbolLayer
)
from qgis.gui import QgsFileWidget
import zipfile
import tempfile
import shutil

# Importar recursos
try:
    from . import resources
except ImportError:
    import resources
from xml.etree import ElementTree as ET
from datetime import datetime

# This loads your .ui file so that PyQt can populate your plugin with the elements from Qt Designer
FORM_CLASS, _ = uic.loadUiType(os.path.join(
    os.path.dirname(__file__), 'kml_kmz_exporter_dialog_base.ui'))


class KmlKmzExporterDialog(QtWidgets.QDialog, FORM_CLASS):
    
    def __init__(self, parent=None):
        """Constructor."""
        super(KmlKmzExporterDialog, self).__init__(parent)
        # Set up the user interface from Designer through FORM_CLASS.
        # After self.setupUi() you can access any designer object by doing
        # self.<objectname>, and you can use autoconnect slots - see
        # http://qt-project.org/doc/qt-4.8/designer-using-a-ui-file.html
        # #widgets-and-dialogs-with-auto-connect
        self.setupUi(self)
        
        # Inicializar variables
        self.iface = None
        self.canvas = None
        self.plugin_dir = os.path.dirname(__file__)
        
        # Configurar el combo box de capas
        self.populate_layer_combo()
        
        # Conectar señales
        self.pushButton_select_output.clicked.connect(self.select_output_file)
        self.pushButton_export.clicked.connect(self.export_to_kml_kmz)
        self.comboBox_layers.currentIndexChanged.connect(self.on_layer_changed)
        
        # Configurar QgsFileWidget si está disponible
        if hasattr(self, 'mQgsFileWidget_output'):
            self.mQgsFileWidget_output.setFilter("KML files (*.kml);;KMZ files (*.kmz);;All files (*)")
        
        # Actualizar vista previa de leyenda
        self.update_legend_preview()
    
    def populate_layer_combo(self):
        """Llenar el combo box con las capas vectoriales del proyecto."""
        self.comboBox_layers.clear()
        
        layers = QgsProject.instance().mapLayers().values()
        vector_layers = [layer for layer in layers if isinstance(layer, QgsVectorLayer)]
        
        if not vector_layers:
            self.comboBox_layers.addItem("No hay capas vectoriales disponibles")
            return
        
        for layer in vector_layers:
            self.comboBox_layers.addItem(layer.name(), layer.id())
    
    def on_layer_changed(self, index):
        """Actualizar vista previa cuando cambia la capa."""
        self.update_legend_preview()
    
    def update_legend_preview(self):
        """Actualizar la vista previa de la leyenda."""
        layer = self.get_current_layer()
        if not layer:
            self.textEdit_legend_preview.setPlainText("No hay capa seleccionada")
            return
        
        legend_html = self.generate_legend_html(layer)
        self.textEdit_legend_preview.setHtml(legend_html)
    
    def get_current_layer(self):
        """Obtener la capa actualmente seleccionada."""
        layer_id = self.comboBox_layers.itemData(self.comboBox_layers.currentIndex())
        if not layer_id:
            return None
        
        return QgsProject.instance().mapLayer(layer_id)
    
    def select_output_file(self):
        """Abrir diálogo para seleccionar archivo de salida."""
        format_type = self.comboBox_format.currentText()
        
        if format_type == "KMZ":
            filter_str = "KMZ files (*.kmz)"
            default_ext = ".kmz"
        else:
            filter_str = "KML files (*.kml)"
            default_ext = ".kml"
        
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Seleccionar archivo de salida",
            "",
            filter_str
        )
        
        if file_path:
            # Asegurar extensión correcta
            if not file_path.lower().endswith(default_ext):
                file_path += default_ext
            
            # Actualizar el QgsFileWidget
            if hasattr(self, 'mQgsFileWidget_output') and self.mQgsFileWidget_output:
                self.mQgsFileWidget_output.setText(file_path)
    
    def export_to_kml_kmz(self):
        """Exportar la capa seleccionada a KML o KMZ."""
        layer = self.get_current_layer()
        if not layer:
            QMessageBox.warning(self, "Error", "Por favor seleccione una capa válida")
            return
        
        # Obtener ruta de salida desde QgsFileWidget
        output_path = ""
        if hasattr(self, 'mQgsFileWidget_output') and self.mQgsFileWidget_output:
            output_path = self.mQgsFileWidget_output.fileName()
        
        if not output_path:
            QMessageBox.warning(self, "Error", "Por favor seleccione un archivo de salida usando el botón '...'")
            return
        
        # Determinar formato
        format_type = self.comboBox_format.currentText()
        is_kmz = format_type == "KMZ"
        
        try:
            # Exportar
            if is_kmz:
                self.export_to_kmz(layer, output_path)
            else:
                self.export_to_kml(layer, output_path)
            
            QMessageBox.information(
                self, 
                "Éxito", 
                f"Archivo exportado correctamente a:\n{output_path}"
            )
            
        except Exception as e:
            QMessageBox.critical(
                self, 
                "Error", 
                f"Error al exportar:\n{str(e)}"
            )
    
    def generate_legend_html(self, layer):
        """Generar HTML para la leyenda de la capa."""
        html = '<div style="font-family: Arial, sans-serif; font-size: 12px;">'
        html += f'<h3 style="color: #2E86AB; border-bottom: 2px solid #2E86AB; padding-bottom: 5px;">{layer.name()}</h3>'
        
        renderer = layer.renderer()
        if not renderer:
            html += '<p>Sin simbología definida</p>'
            html += '</div>'
            return html
        
        # Obtener información del renderer
        if isinstance(renderer, QgsCategorizedSymbolRenderer):
            html += '<table style="width: 100%; border-collapse: collapse;">'
            categories = renderer.categories()
            for cat in categories:
                symbol = cat.symbol()
                label = cat.label()
                value = cat.value()
                
                # Obtener color del símbolo
                color = self.get_symbol_color(symbol, layer.geometryType())
                
                html += f'''
                <tr style="border-bottom: 1px solid #ddd;">
                    <td style="padding: 5px; width: 30px;">
                        <div style="width: 20px; height: 20px; background-color: {color}; border: 1px solid #999;"></div>
                    </td>
                    <td style="padding: 5px;">{label}</td>
                </tr>
                '''
            html += '</table>'
        
        elif isinstance(renderer, QgsSingleSymbolRenderer):
            symbol = renderer.symbol()
            color = self.get_symbol_color(symbol, layer.geometryType())
            
            html += f'''
            <div style="margin-top: 10px; padding: 10px; background-color: #f5f5f5; border-radius: 5px;">
                <div style="display: inline-block; width: 20px; height: 20px; background-color: {color}; border: 1px solid #999; vertical-align: middle; margin-right: 10px;"></div>
                <span>{layer.name()}</span>
            </div>
            '''
        
        html += '</div>'
        return html
    
    def get_symbol_color(self, symbol, geometry_type):
        """Obtener color del símbolo en formato hexadecimal."""
        try:
            if geometry_type == QgsWkbTypes.PointGeometry:
                # Para puntos, obtener color del símbolo
                if symbol.symbolLayer(0):
                    color = symbol.color()
                    return '#{:02x}{:02x}{:02x}'.format(color.red(), color.green(), color.blue())
            elif geometry_type == QgsWkbTypes.LineGeometry:
                # Para líneas
                if symbol.symbolLayer(0):
                    color = symbol.color()
                    return '#{:02x}{:02x}{:02x}'.format(color.red(), color.green(), color.blue())
            elif geometry_type == QgsWkbTypes.PolygonGeometry:
                # Para polígonos, obtener color de relleno
                if symbol.symbolLayer(0):
                    color = symbol.color()
                    return '#{:02x}{:02x}{:02x}{:02x}'.format(
                        color.red(), color.green(), color.blue(), int(color.alpha() * 0.5)
                    )
        except:
            pass
        
        return '#CCCCCC'
    
    def export_to_kml(self, layer, output_path):
        """Exportar capa a KML con leyenda embebida."""
        # Transformar a WGS84 si es necesario
        crs_source = layer.sourceCrs()
        crs_dest = QgsCoordinateReferenceSystem('EPSG:4326')
        
        if crs_source != crs_dest:
            transform = QgsCoordinateTransform(crs_source, crs_dest, QgsProject.instance())
        else:
            transform = None
        
        # Generar KML
        kml_content = self.generate_kml_content(layer, transform)
        
        # Escribir archivo
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(kml_content)
    
    def export_to_kmz(self, layer, output_path):
        """Exportar capa a KMZ con leyenda embebida."""
        # Crear directorio temporal
        temp_dir = tempfile.mkdtemp()
        
        try:
            # Transformar a WGS84 si es necesario
            crs_source = layer.sourceCrs()
            crs_dest = QgsCoordinateReferenceSystem('EPSG:4326')
            
            if crs_source != crs_dest:
                transform = QgsCoordinateTransform(crs_source, crs_dest, QgsProject.instance())
            else:
                transform = None
            
            # Generar KML
            kml_content = self.generate_kml_content(layer, transform)
            
            # Guardar KML en directorio temporal
            kml_path = os.path.join(temp_dir, 'doc.kml')
            with open(kml_path, 'w', encoding='utf-8') as f:
                f.write(kml_content)
            
            # Crear archivo KMZ (ZIP con extensión .kmz)
            with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as kmz:
                kmz.write(kml_path, 'doc.kml')
                
                # Agregar iconos si existen
                icons_dir = os.path.join(temp_dir, 'icons')
                if os.path.exists(icons_dir):
                    for icon_file in os.listdir(icons_dir):
                        kmz.write(os.path.join(icons_dir, icon_file), f'icons/{icon_file}')
        
        finally:
            # Limpiar directorio temporal
            shutil.rmtree(temp_dir, ignore_errors=True)
    
    def generate_kml_content(self, layer, transform):
        """Generar contenido KML con leyenda embebida."""
        # Encabezado KML
        kml = '<?xml version="1.0" encoding="UTF-8"?>\n'
        kml += '<kml xmlns="http://www.opengis.net/kml/2.2">\n'
        kml += '<Document>\n'
        
        # Información del documento
        kml += f'  <name>{layer.name()}</name>\n'
        kml += f'  <description><![CDATA[\n'
        kml += f'    <div style="font-family: Arial, sans-serif;">\n'
        kml += f'      <h2>{layer.name()}</h2>\n'
        kml += f'      <p>Exportado desde QGIS el {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</p>\n'
        kml += f'      <h3>Leyenda:</h3>\n'
        kml += self.generate_legend_html(layer)
        kml += f'    </div>\n'
        kml += f'  ]]></description>\n'
        
        # Estilo por defecto
        kml += '  <Style id="default_style">\n'
        kml += '    <IconStyle>\n'
        kml += '      <scale>1.0</scale>\n'
        kml += '    </IconStyle>\n'
        kml += '  </Style>\n'
        
        # Folder para las características
        kml += f'  <Folder>\n'
        kml += f'    <name>{layer.name()}</name>\n'
        kml += f'    <open>1</open>\n'
        
        # Iterar sobre las características
        for feature in layer.getFeatures():
            geom = feature.geometry()
            
            if transform:
                geom.transform(transform)
            
            # Obtener atributos
            attributes = feature.attributes()
            fields = layer.fields()
            
            # Construir descripción HTML
            description = '<![CDATA[\n<div style="font-family: Arial, sans-serif;">\n'
            description += f'<h3>{layer.name()}</h3>\n'
            description += '<table style="width: 100%; border-collapse: collapse;">\n'
            
            for i, field in enumerate(fields):
                field_name = field.name()
                field_value = attributes[i] if i < len(attributes) else ''
                
                if field_value is not None:
                    description += f'  <tr style="border-bottom: 1px solid #ddd;">\n'
                    description += f'    <td style="padding: 5px; font-weight: bold;">{field_name}:</td>\n'
                    description += f'    <td style="padding: 5px;">{field_value}</td>\n'
                    description += f'  </tr>\n'
            
            description += '</table>\n'
            description += '</div>\n]]>'
            
            # Generar geometría KML según tipo
            geometry_type = layer.geometryType()
            
            if geometry_type == QgsWkbTypes.PointGeometry:
                point = geom.asPoint()
                kml += f'    <Placemark>\n'
                kml += f'      <name>{feature.id()}</name>\n'
                kml += f'      <description>{description}</description>\n'
                kml += f'      <Point>\n'
                kml += f'        <coordinates>{point.x()},{point.y()}</coordinates>\n'
                kml += f'      </Point>\n'
                kml += f'    </Placemark>\n'
            
            elif geometry_type == QgsWkbTypes.LineGeometry:
                line = geom.asPolyline()
                coords = ' '.join([f'{p.x()},{p.y()}' for p in line])
                kml += f'    <Placemark>\n'
                kml += f'      <name>Línea {feature.id()}</name>\n'
                kml += f'      <description>{description}</description>\n'
                kml += f'      <LineString>\n'
                kml += f'        <tessellate>1</tessellate>\n'
                kml += f'        <coordinates>{coords}</coordinates>\n'
                kml += f'      </LineString>\n'
                kml += f'    </Placemark>\n'
            
            elif geometry_type == QgsWkbTypes.PolygonGeometry:
                polygon = geom.asPolygon()
                if polygon:
                    # Exterior ring
                    exterior = polygon[0]
                    coords = ' '.join([f'{p.x()},{p.y()}' for p in exterior])
                    
                    kml += f'    <Placemark>\n'
                    kml += f'      <name>Polígono {feature.id()}</name>\n'
                    kml += f'      <description>{description}</description>\n'
                    kml += f'      <Polygon>\n'
                    kml += f'        <outerBoundaryIs>\n'
                    kml += f'          <LinearRing>\n'
                    kml += f'            <tessellate>1</tessellate>\n'
                    kml += f'            <coordinates>{coords}</coordinates>\n'
                    kml += f'          </LinearRing>\n'
                    kml += f'        </outerBoundaryIs>\n'
                    kml += f'      </Polygon>\n'
                    kml += f'    </Placemark>\n'
        
        kml += '  </Folder>\n'
        kml += '</Document>\n'
        kml += '</kml>\n'
        
        return kml
