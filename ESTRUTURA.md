# Mapa do código do GeoINCRA

O QGIS chama **classFactory** em [__init__.py](__init__.py). O arquivo [plugin.py](plugin.py) controla o carregamento do provedor e das quatro funções de [expressoes.py](expressoes.py). O registro das ferramentas fica em [provider.py](provider.py).

## Ferramentas

As pastas seguem os grupos da caixa de ferramentas do QGIS. Para editar parâmetros, ajuda ou execução, abra o arquivo da linha correspondente.

### 1. Consultas a bases de referência

| Ferramenta | Arquivo anterior | Arquivo atual | Classe | ID interno |
|---|---|---|---|---|
| a. Consultar base do INCRA | connectbase.py | [consultar_base_incra.py](algorithms/consultas/consultar_base_incra.py) | ConsultarBaseIncra | `connectbase` |
| b. Camadas de Interesse | layersOfInterest.py | [consultar_camadas_interesse.py](algorithms/consultas/consultar_camadas_interesse.py) | ConsultarCamadasInteresse | `layersofinterest` |

### 2. Fluxo de processamento

| Ferramenta | Arquivo anterior | Arquivo atual | Classe | ID interno |
|---|---|---|---|---|
| a. Alimentar camada vértice | addFeat.py | [alimentar_camada_vertice.py](algorithms/processamento/alimentar_camada_vertice.py) | AlimentarCamadaVertice | `addFeat` |
| b. CSV do INCRA para camada PointZ | addWkt.py | [converter_csv_point_z.py](algorithms/processamento/converter_csv_point_z.py) | ConverterCsvPointZ | `addWkt` |
| c. Preencher código do vértice | fillCodes.py | [preencher_codigo_vertice.py](algorithms/processamento/preencher_codigo_vertice.py) | PreencherCodigoVertice | `fillcodes` |
| d. Dividir parcela por Estrada | dividedByRoad.py | [dividir_parcela_estrada.py](algorithms/processamento/dividir_parcela_estrada.py) | DividirParcelaEstrada | `dividedbyroad` |
| e. Interpolar vértice V | interpVerticeV.py | [interpolar_vertice_v.py](algorithms/processamento/interpolar_vertice_v.py) | InterpolarVerticeV | `interpolarverticev` |

### 3. Preenchimento da planilha ODS

| Ferramenta | Arquivo anterior | Arquivo atual | Classe | ID interno |
|---|---|---|---|---|
| a. Baixar planilha ODS do SIGEF | getSpreadsheet.py | [baixar_planilha_sigef.py](algorithms/planilhas/baixar_planilha_sigef.py) | BaixarPlanilhaSigef | `modeloplanilha` |
| b. Gerar TXT para Planilha ODS | createTemplate.py | [gerar_txt_planilha.py](algorithms/planilhas/gerar_txt_planilha.py) | GerarTxtPlanilha | `createtemplate` |
| c. GeoRural para Planilha ODS | createTemplate2.py | [georural_para_planilha.py](algorithms/planilhas/georural_para_planilha.py) | GeoRuralParaPlanilha | `GeoRural2ODS` |

### 4. Importação como camadas no QGIS

| Ferramenta | Arquivo anterior | Arquivo atual | Classe | ID interno |
|---|---|---|---|---|
| a. Importar planilha ODS (.ods) | layersFromSheet.py | [importar_planilha_ods.py](algorithms/importacao/importar_planilha_ods.py) | ImportarPlanilhaOds | `layersfromsheet` |
| b. Memorial do Sigef para Camadas (.pdf) | layersFromPDF.py | [importar_memorial_pdf.py](algorithms/importacao/importar_memorial_pdf.py) | ImportarMemorialPdf | `layersfrompdf` |

### 5. Conversão e integração

| Ferramenta | Arquivo anterior | Arquivo atual | Classe | ID interno |
|---|---|---|---|---|
| a. Conversor de Memorial do Sigef para Cartórios | conversorMemorial.py | [converter_memorial_cartorio.py](algorithms/conversao/converter_memorial_cartorio.py) | ConverterMemorialCartorio | `conversormemorial` |
| b. GeoRural para TopoGeo (plantas topográficas) | toTopoGeo.py | [georural_para_topogeo.py](algorithms/conversao/georural_para_topogeo.py) | GeoRuralParaTopoGeo | `totopogeo` |

## Auxiliares

| Módulo | Responsabilidade |
|---|---|
| [caminhos.py](auxiliares/caminhos.py) | Raiz do plugin, pasta de dados e cache do usuário |
| [rede.py](auxiliares/rede.py) | Requisições pelo gerenciador de rede do QGIS, redirecionamentos e limites |
| [armazenamento.py](auxiliares/armazenamento.py) | Catálogo GeoOne, índices, integridade dos downloads, cache e arquivo das UFs |
| [acervo_fundiario.py](auxiliares/acervo_fundiario.py) | Consulta direta ao serviço legado por UF, chamada internamente pela consulta ao INCRA |
| [simbologia.py](auxiliares/simbologia.py) | Regras de estilo do SIGEF e do SNCI e nomes dos status |
| [geodesia.py](auxiliares/geodesia.py) | Coordenadas, área e perímetro no sistema geodésico local |
| [memorial_pdf.py](auxiliares/memorial_pdf.py) | Leitura de memoriais PDF e formatação HTML |
| [dependencias.py](auxiliares/dependencias.py) | Bibliotecas opcionais para PDF e XML |

## Recursos e manutenção

- **data/** contém o modelo ODS e a macro do LibreOffice. **images/** contém ícones e imagens da ajuda. Os limites das UFs são baixados no cache.
- Use nomes de arquivo em `snake_case` e nomes de classe em `PascalCase`. Por exemplo, `consultar_base_incra.py` contém `ConsultarBaseIncra`.
- Para adicionar uma ferramenta, escolha o grupo em **algorithms/**, crie um módulo, importe a classe em **provider.py** e inclua a classe em `FERRAMENTAS`. Mantenha auxiliares independentes do provedor.
- Preserve os valores de `name()`, `groupId()` e as chaves dos parâmetros e saídas de ferramentas existentes. Modelos e scripts do Processamento podem depender desses valores.
- As importações diretas de módulos antigos mudaram. Prefira chamar as ferramentas pelo Processamento do QGIS.
