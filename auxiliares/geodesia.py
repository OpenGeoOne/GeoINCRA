# -*- coding: utf-8 -*-

"""
/***************************************************************************
 GeoINCRA - Functions
                                 A QGIS plugin
        begin                : 2026-01-06
        copyright            : (C) 2026 by Tiago Prudencio and Leandro França
        email                : suporte@geoone.com.br
***************************************************************************/
"""

__author__ = 'Tiago Prudencio and Leandro França'
__date__ = '2026-01-06'
__copyright__ = '(C) 2026 by Tiago Prudencio and Leandro França'

from qgis.core import (
    QgsPointXY
)
from numpy import radians, arctan, pi, sin, cos, sqrt, array
from qgis.core import QgsEllipsoidUtils
import numpy as np
import math


# Funções obtidas do plugin LFTools

def distEuclidiana2D(p1, p2):
    return float(np.sqrt((p1.x() - p2.x())**2 + (p1.y() - p2.y())**2))

def distEuclidiana3D(p1, p2):
    return float(np.sqrt((p1.x() - p2.x())**2 + (p1.y() - p2.y())**2  + (p1.z() - p2.z())**2))

def areaGauss(coords):
    soma = 0
    tam = len(coords)
    for k in range(tam):
        P1 = coords[ -1 if k==0 else k-1]
        P2 = coords[k]
        P3 = coords[ 0 if k==(tam-1) else (k+1)]
        soma += P2.x()*(P1.y() - P3.y())
    return soma/2


def Distancia(coords, dim):
    soma = 0
    tam = len(coords)
    for k in range(tam-1):
        P1 = coords[k]
        P2 = coords[k+1]
        if dim.lower() == '3d':
            soma += distEuclidiana3D(P1,P2)
        else: # '2d'
            soma += distEuclidiana2D(P1,P2)
    return float(soma)


def geom2PointList(geom):
    """
    Converte uma QgsGeometry em listas de QgsPoint, considerando seu tipo:
    - Point: retorna QgsPoint ou lista de QgsPoint
    - Line: retorna lista de pontos ou lista de listas de pontos
    - Polygon: retorna lista de anéis, cada um como lista de QgsPoint
    """
    tipo = geom.type()

    if tipo == 0:  # Ponto
        if geom.isMultipart():
            const1 = geom.constGet()
            return [const1.childGeometry(k) for k in range(len(geom.asMultiPoint()))]
        else:
            return geom.constGet()

    elif tipo == 1:  # Linha
        const1 = geom.constGet()
        if geom.isMultipart():
            return [
                [const1.childGeometry(k).childPoint(m) for m in range(len(linha))]
                for k, linha in enumerate(geom.asMultiPolyline())
            ]
        else:
            return [const1.childPoint(k) for k in range(len(geom.asPolyline()))]

    elif tipo == 2:  # Polígono
        const1 = geom.constGet()
        if geom.isMultipart():
            return [
                [
                    [const1.childGeometry(k).childGeometry(m).childPoint(n)
                     for n in range(len(anel))]
                    for m, anel in enumerate(poligono)
                ]
                for k, poligono in enumerate(geom.asMultiPolygon())
            ]
        else:
            return [
                [const1.childGeometry(k).childPoint(m)
                 for m in range(len(anel))]
                for k, anel in enumerate(geom.asPolygon())
            ]

# Conversão de coordenadas geodésicas para geocêntricas
def geod2geoc(lon, lat, h, a, f):
    lon = radians(lon)
    lat = radians(lat)
    e2 = f*(2-f) # primeira excentricidade
    N = a/sqrt(1-(e2*sin(lat)**2))
    X = (N+h)*cos(lat)*cos(lon)
    Y = (N+h)*cos(lat)*sin(lon)
    Z = (N*(1-e2)+h)*sin(lat)
    return (X,Y,Z)

# Conversão de coordenadas geocêntricas para geodésicas
def geoc2geod(X, Y, Z, a, f):
    b = a*(1-f)
    e2 = f*(2-f) # primeira excentricidade
    e2_2 = e2/(1-e2) # segunda excentricidade
    tg_u = (a/b)*Z/sqrt(X**2 + Y**2)
    sen_u = tg_u/sqrt(1+tg_u**2)
    cos_u = 1/sqrt(1+tg_u**2)
    lon = arctan(Y/X)
    lat = arctan( (Z+ e2_2 * b * sen_u**3) / (sqrt(X**2 + Y**2) - e2 * a * cos_u**3))
    N = a/sqrt(1-(e2*sin(lat)**2))
    h = sqrt(X**2 + Y**2)/cos(lat) - N
    lon = lon/pi*180
    lat = lat/pi*180
    return (lon, lat, h)

# Conversão de Coordenadas Geocêntrica para Topocêntricas
def geoc2enu(X, Y, Z, lon0, lat0, Xo, Yo, Zo):
    lon = radians(lon0)
    lat = radians(lat0)

    M = array(
    [
    [  -sin(lon),                     cos(lon),                 0 ],
    [  -sin(lat)*cos(lon),   -sin(lat)*sin(lon),          cos(lat)],
    [   cos(lat)*cos(lon),    cos(lat)*sin(lon),          sin(lat)]
    ]
    )

    T = array(
    [[X - Xo], [Y-Yo], [Z-Zo]]
    )

    Fo = array([[15e4],[25e4],[0]]) # False E and N

    R = M@T + Fo
    return (R[0,0], R[1,0], R[2,0])


def OrigemSGL(lon0, lat0, h0, crsGeo):
    ellipsoid_id = crsGeo.ellipsoidAcronym()
    ellipsoid = QgsEllipsoidUtils.ellipsoidParameters(ellipsoid_id)
    a = ellipsoid.semiMajor
    f_inv = ellipsoid.inverseFlattening
    f = 1/f_inv
    X0, Y0, Z0 = geod2geoc(lon0, lat0, h0, a, f)
    return (X0, Y0, Z0, a, f)


# Area no SGL
def AreaPerimetroParteSGL(coordsXYZ, crsGeo):
    lon,lat,alt = [],[],[]
    for pnt in coordsXYZ[:-1]:
        lon +=[pnt.x()]
        lat +=[pnt.y()]
        if str(pnt.z()) != 'nan':
            alt += [pnt.z()]
        else:
            alt += [0]
    lon0 = np.array(lon).mean()
    lat0 = np.array(lat).mean()
    h0 = np.array(alt).mean()
    Xo, Yo, Zo, a, f = OrigemSGL(lon0, lat0, h0, crsGeo)
    # CONVERSÃO DAS COORDENADAS
    coordsSGL = []
    for coord in coordsXYZ:
        lon = coord.x()
        lat = coord.y()
        h = coord.z() if str(coord.z()) != 'nan' else 0
        X, Y, Z = geod2geoc(lon, lat, h, a, f)
        E, N, U = geoc2enu(X, Y, Z, lon0, lat0, Xo, Yo, Zo)
        coordsSGL += [QgsPointXY(E, N)]
    return (abs(areaGauss(coordsSGL)), Distancia(coordsSGL, '2D'))


def areaSGL(geomGeo, crsGeo):
    if geomGeo.isMultipart():
        coordsXYZ = geom2PointList(geomGeo)
        area_final = 0
        for coordsGeo in coordsXYZ:
            area_final += AreaPerimetroParteSGL(coordsGeo[0], crsGeo)[0]
            n_aneis = len(coordsGeo)
            if n_aneis > 1:
                for w in range(1, n_aneis):
                    area_final -= AreaPerimetroParteSGL(coordsGeo[w], crsGeo)[0]
    else:
        coordsGeo = geom2PointList(geomGeo)
        area_final = AreaPerimetroParteSGL(coordsGeo[0], crsGeo)[0]
        n_aneis = len(coordsGeo)
        if n_aneis > 1:
            for w in range(1, n_aneis):
                area_final -= AreaPerimetroParteSGL(coordsGeo[w], crsGeo)[0]

    return area_final


def perimetroSGL(geomGeo, crsGeo):
    if geomGeo.isMultipart():
        coordsXYZ = geom2PointList(geomGeo)
        perimetroSGL = 0
        for coordsGeo in coordsXYZ:
            perimetroSGL += AreaPerimetroParteSGL(coordsGeo[0], crsGeo)[1]
    else:
        coordsGeo = geom2PointList(geomGeo)
        perimetroSGL = AreaPerimetroParteSGL(coordsGeo[0], crsGeo)[1]
    return float(perimetroSGL)


def dd2dms(dd, n_digits):
    if dd is None:
        raise ValueError("dd não pode ser None")
    if not isinstance(n_digits, int):
        raise TypeError("n_digits deve ser um inteiro")
    dd = float(dd)
    if not math.isfinite(dd):
        raise ValueError("dd deve ser um número finito")
    sign = '-' if dd < 0 else ''
    value = abs(dd)

    degrees = int(math.floor(value))
    decimal_degrees = round(value - degrees, 12)

    # Case 1: degrees, minutes and seconds
    if n_digits >= 0:
        minutes_float = decimal_degrees * 60
        minutes = int(math.floor(minutes_float))

        decimal_minutes = round(minutes_float - minutes, 12)
        seconds = round(decimal_minutes * 60, n_digits)

        if seconds >= 60:
            seconds = 0
            minutes += 1

        if minutes >= 60:
            minutes = 0
            degrees += 1

        text = f"{sign}{degrees}°{minutes:02d}'"

        if n_digits == 0:
            text += f'{int(seconds):02d}"'
        else:
            width = 3 + n_digits
            text += f'{seconds:0{width}.{n_digits}f}"'

        return text

    # Case 2: degrees and integer minutes
    elif n_digits == -1:
        minutes = round(decimal_degrees * 60)

        if minutes >= 60:
            minutes = 0
            degrees += 1

        return f"{sign}{degrees}°{minutes:02d}'"

    # Case 3: degrees and decimal minutes
    else:
        minute_decimals = -1 * (n_digits + 1)

        minutes = round(decimal_degrees * 60, minute_decimals)

        if minutes >= 60:
            minutes = 0
            degrees += 1

        width = 3 + minute_decimals

        return f"{sign}{degrees}°{minutes:0{width}.{minute_decimals}f}'"
