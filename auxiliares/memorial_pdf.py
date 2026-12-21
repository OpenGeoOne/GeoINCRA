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

import re
from .dependencias import ensure_pypdf2

def str2HTML(texto):
    if texto:
        dicHTML = {'Á': '&Aacute;',     'á': '&aacute;',        'Â': '&Acirc;', 'â': '&acirc;', 'À': '&Agrave;',        'à': '&agrave;',        'Å': '&Aring;', 'å': '&aring;', 'Ã': '&Atilde;',        'ã': '&atilde;',        'Ä': '&Auml;',  'ä': '&auml;', 'ú': '&uacute;', 'Ú': '&Uacute;', 'Æ': '&AElig;',        'æ': '&aelig;', 'É': '&Eacute;',        'é': '&eacute;',        'Ê': '&Ecirc;', 'ê': '&ecirc;', 'È': '&Egrave;',        'è': '&egrave;',        'Ë': '&Euml;',  'ë': '&Euml;',  'Ð': '&ETH;',   'ð': '&eth;',   'Í': '&Iacute;',        'í': '&iacute;',        'Î': '&Icirc;', 'î': '&icirc;', 'Ì': '&Igrave;',        'ì': '&igrave;',        'Ï': '&Iuml;',  'ï': '&iuml;',  'Ó': '&Oacute;',        'ó': '&oacute;',        'Ô': '&Ocirc;', 'ô': '&ocirc;', 'Ò': '&Ograve;', 'Õ': '&Otilde;', 'õ': '&otilde;',      'ò': '&ograve;',        'Ø': '&Oslash;',        'ø': '&oslash;',        'Ù': '&Ugrave;',        'ù': '&ugrave;',        'Ü': '&Uuml;',  'ü': '&uuml;',  'Ç': '&Ccedil;',        'ç': '&ccedil;',        'Ñ': '&Ntilde;',        'ñ': '&ntilde;',        'Ý': '&Yacute;',        'ý': '&yacute;',        '"': '&quot;', '”': '&quot;',   '<': '&lt;',    '>': '&gt;',    '®': '&reg;',   '©': '&copy;',  '\'': '&apos;', 'ª': '&ordf;', 'º': '&ordm;', '°':'&deg;', '²':'&sup2;', '¿':'&iquest;', '¡':'&iexcl;', '–': '&ndash;'}
        for item in dicHTML:
            if item in texto:
                texto = texto.replace(item, dicHTML[item])
        return texto
    else:
        return ''
    

def LerPDF(pdf_path, feedback = None):

    PdfReader = ensure_pypdf2(feedback)
    if PdfReader is None:
        raise ImportError(
            '''A biblioteca PyPDF2 é necessária para importar arquivos PDF. Tente instalar utilizando pip pelo OSGeo4W Shell: 
            pip install PyPDF2
            Mais dicas de instalação de bibliotecas Python estão disponíveis em: https://geoone.com.br/corrigir-erros-de-importacao-python-qgis/'''
        )

    # Lendo arquivo PDF
    reader = PdfReader(pdf_path)
    text = ''
    # Iterar por cada página do PDF
    for page_num, page in enumerate(reader.pages):
        text += page.extract_text()

    dic = {
    'Denominação:': '',
    'Proprietário:': '',
    'Proprietário(a):': '',
    'Matrícula do imóvel:': '',
    'Transcrição do imóvel:': '',
    'Natureza da Área:': '',
    'CPF:': '',
    'CNJP:': '',
    'Município/UF:': '',
    'Código INCRA/SNCR:': '',
    'Responsável Técnico:': '',
    'Responsável Técnico(a):': '',
    'Formação:': '',
    'Conselho Profissional:': '',
    'Código de credenciamento:': '',
    'Documento de RT:': '',
    'Cartório (CNS):': '',
    'Área (Sistema Geodésico Local)': '',
    'Perímetro (m)': '',
    'Data Certificação:': '',
    'Data da Geração:' : '',
    }

    lista_cod = []
    dic_cod = {}
    ind_encravado = []

    # Dividir o texto em linhas
    lines = text.splitlines()
    item = None
    sentinela = False
    sentinela2 = False
    cont = 0
    pattern = r'\s*[A-Z0-9]{3,4}-[PMOV]-[A-Z0-9]{1,6}(?:,\s*[A-Z0-9]{3,4}-[PMOV]-[A-Z0-9]{1,6})*'

    for line in lines:
        
        if sentinela:
            dic[item] = line
            sentinela = False

        for item in dic:
            if item in line:
                sentinela = True
                break

        if cont == 8:
            cont = 0
            sentinela2 = False

        if bool(re.fullmatch(pattern, line)):
            if cont == 0:
                codigo = line.strip()
                lista_cod.append(codigo)
                sentinela2 = True

        if 'Área encravada' in line:
            ind_encravado.append(len(lista_cod))

        elif sentinela2:
            cont += 1
            if cont == 1:
                dic_cod[lista_cod[-1]] = {'lon':'', 'lat':'', 'h':'', 'cns':'', 'matr':'', 'confr': '', 'az': '', 'dist': '', 'texto_confr': '', 'vante': ''}
            if cont == 2:
                dic_cod[lista_cod[-1]]['lon'] = line.strip()
            if cont == 3:
                dic_cod[lista_cod[-1]]['lat'] = line.strip()
            if cont == 4:
                dic_cod[lista_cod[-1]]['h'] = line.strip()
            if cont == 5:
                dic_cod[lista_cod[-1]]['vante'] = line.strip()
            if cont == 6:
                dic_cod[lista_cod[-1]]['az'] = line.strip()
            if cont == 7:
                dic_cod[lista_cod[-1]]['dist'] = line.strip()
            if cont == 8:
                try:
                    cns,mat,confr = line.strip().split('|')
                    cns = cns.split(':')[-1].strip()
                    matr = mat.strip().split()
                    if len(matr) == 2:
                        matr = matr[-1]
                    else:
                        matr = " ".join(matr[1:])
                    confr = confr.strip()
                    dic_cod[lista_cod[-1]]['cns'] = cns
                    dic_cod[lista_cod[-1]]['matr'] = matr
                    dic_cod[lista_cod[-1]]['confr'] = confr
                    dic_cod[lista_cod[-1]]['texto_confr'] = line
                except Exception:
                    dic_cod[lista_cod[-1]]['confr'] = line.strip()
                    dic_cod[lista_cod[-1]]['texto_confr'] = line
    
    return dic, lista_cod, dic_cod, ind_encravado