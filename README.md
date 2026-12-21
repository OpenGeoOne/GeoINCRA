<p align="center">
  <img src="images/geoincra_logo.png" alt="Logotipo do GeoINCRA" width="90">
</p>

# GeoINCRA

[![QGIS 3.40–4.x](https://img.shields.io/badge/QGIS-3.40--4.x-80b918)](metadata.txt)
[![License GPLv3](https://img.shields.io/badge/License-GPLv3-007ec6)](LICENSE)
[![Python 3.12 (testado)](https://img.shields.io/badge/Python-3.12%20%28testado%29-d4ac0d)](ESTRUTURA.md)

GeoINCRA is a QGIS plugin built for rural land surveying and georeferencing in Brazil. It helps surveyors access INCRA data, prepare SIGEF spreadsheets and work with Brazilian cadastral records.

O **GeoINCRA** reúne 14 ferramentas para o georreferenciamento de imóveis rurais no QGIS. Você pode consultar parcelas, organizar vértices e limites, preparar a planilha do Sistema de Gestão Fundiária (SIGEF) e transformar memoriais descritivos em camadas ou documentos HTML.

[Primeiros passos](#primeiros-passos) · [Fontes dos dados](#fontes-dos-dados) · [Ferramentas](#ferramentas) · [Expressões](#expressões) · [GeoRural](#banco-de-dados-georural) · [Vídeos](#vídeos) · [Curso](#curso-geoincra-no-qgis)

## Primeiros passos

1. No QGIS, abra **Complementos → Gerenciar e Instalar Complementos**, pesquise **GeoINCRA** e instale o complemento. A versão publicada está no [repositório oficial do QGIS](https://plugins.qgis.org/plugins/GeoINCRA/).
2. Abra **Processamento → Caixa de Ferramentas** e procure **Consultar base do INCRA**.
3. Desenhe um retângulo sobre a área de interesse e selecione **SIGEF**. Para usar a cópia da GeoOne, marque **Consultar backup da GeoOne**.
4. Clique em **Executar**. A consulta retorna as geometrias completas que intersectam o retângulo. No painel de camadas, expanda a legenda para controlar a visibilidade das categorias.

Este guia descreve a **versão 2.1.0** do código neste repositório, com compatibilidade declarada para QGIS 3.40 a 4.x. A versão disponível no gerenciador de complementos pode ser anterior.

## Fontes dos dados

Em **Consultar base do INCRA**, a opção **Consultar backup da GeoOne** vem desmarcada. Assim, a ferramenta tenta consultar o serviço de origem. Marque a opção para usar os arquivos do [backup da GeoOne no Hugging Face](https://huggingface.co/datasets/GeoOne/incra-brasil).

| Camada | Consulta direta | O que aparece no mapa |
|---|---|---|
| SIGEF | Geoportal do INCRA | Uma camada com todas as naturezas e situações por padrão. O grupo de cada parcela é definido pelos atributos `natureza` e `status`. |
| SNCI | Acervo Fundiário | Uma camada com imóveis particulares e públicos. O campo `natureza` identifica a classificação da base de origem. |
| Assentamentos e territórios quilombolas | Acervo Fundiário | Uma camada por consulta, conforme a opção escolhida. |

**Faixas de domínio do DNIT.** Abra **Camadas de Interesse**, selecione **Faixas de domínio 2024 (DNIT)** e defina a área de consulta. A ferramenta usa automaticamente o backup da GeoOne.

**SIGEF.** Em **Parâmetros avançados**, selecione as naturezas e os status desejados. Por exemplo, para consultar somente imóveis particulares registrados, escolha **Particular** e **Registrada**. Quando houver um identificador compatível, o campo `base_INCRA` oferece links para a parcela, os vértices em CSV e os limites em Shapefile.

**Simbologia.** No SNCI, os contornos são tracejados e as hachuras indicam imóveis públicos. No SIGEF, as hachuras identificam as naturezas **Gleba Pública** e **Floresta Pública**. A legenda não comprova o domínio jurídico do imóvel.

**Data e volume do backup.** A data no nome da camada e no log indica quando a GeoOne gerou a cópia. A data de atualização na fonte pode ser diferente. A ferramenta seleciona arquivos FlatGeobuf pela extensão, verifica a integridade com SHA-256 e reutiliza os arquivos em cache. Para o SIGEF, a grade tem células de 0,5° × 0,5°. Os filtros de atributos restringem a saída, mas não diminuem os arquivos necessários para cobrir a mesma área. Se a consulta ultrapassar 300 arquivos ou 512 MiB, reduza o retângulo.

**Consulta por estado.** Na primeira consulta direta ao Acervo Fundiário, o plugin baixa os [limites das UFs](https://huggingface.co/datasets/GeoOne/incra-brasil/blob/main/layers/BR_UF_2020.fgb) da GeoOne (6,87 MiB). O arquivo fica em cache. A consulta aos imóveis continua dependendo da disponibilidade do serviço do INCRA.

## Ferramentas

### 1. Consultas a bases de referência

| Ferramenta | Para que serve |
|---|---|
| Consultar base do INCRA | Consultar SIGEF, SNCI, assentamentos e territórios quilombolas. |
| Camadas de interesse | Consultar dados complementares do IBGE, ICMBio e DNIT, como municípios, estações geodésicas, áreas de conservação e faixas de domínio. |

### 2. Fluxo de processamento

| Ferramenta | Para que serve |
|---|---|
| Alimentar camada vértice | Copiar pontos para a camada de vértices do GeoRural, associando campos de código, método e precisão. |
| CSV do INCRA para camada PointZ | Converter pontos em WKT para uma camada com altitude Z. |
| Preencher código do vértice | Gerar códigos a partir do credenciado, do tipo de vértice e da sequência. |
| Dividir parcela por estrada | Separar a área do imóvel pela faixa de domínio da estrada e criar os vértices de interseção. |
| Interpolar vértice V | Estimar a altitude e as precisões dos vértices virtuais a partir de vértices próximos. |

### 3. Preenchimento da planilha ODS

| Ferramenta | Para que serve |
|---|---|
| Baixar planilha ODS do SIGEF | Salvar uma cópia em branco do modelo incluído no plugin. |
| Gerar TXT para Planilha ODS | Preparar os dados do perímetro em texto para preencher a planilha. |
| GeoRural para Planilha ODS | Preencher o modelo a partir das camadas de vértices, limites e parcela usando o LibreOffice Calc. |

Para gerar o TXT ou preencher a ODS, informe uma única parcela e confira se os pontos dos limites e do polígono têm correspondentes na camada de vértices. O preenchimento automático depende do LibreOffice e do suporte a macros Python. Se a automação não concluir, use a ferramenta de geração de TXT para preencher o modelo manualmente.

### 4. Importação como camadas no QGIS

| Ferramenta | Para que serve |
|---|---|
| Importar planilha ODS (.ods) | Ler a planilha do SIGEF e criar as camadas de vértices, limites e parcelas. |
| Memorial do SIGEF para Camadas (.pdf) | Extrair as coordenadas e confrontações de um memorial do SIGEF com texto selecionável. |

### 5. Conversão e integração

| Ferramenta | Para que serve |
|---|---|
| Conversor de Memorial do SIGEF para Cartórios | Gerar versões textual e tabular do memorial em HTML. |
| GeoRural para TopoGeo (plantas topográficas) | Transferir pontos, linhas e polígonos para as camadas correspondentes do TopoGeo. |

## Expressões

Na Calculadora de Campo, procure o grupo **GeoINCRA**. As funções calculam área e perímetro no Sistema Geodésico Local (SGL).

| Medida | Feição atual | Geometria e sistema de referência explícitos |
|---|---|---|
| Área | `$areaINCRA` | `areaINCRA($geometry, 'EPSG:4674')` |
| Perímetro | `$perimetroINCRA` | `perimetroINCRA($geometry, 'EPSG:4674')` |

Nos exemplos da última coluna, substitua `EPSG:4674` pelo sistema de referência da geometria de entrada.

## Banco de dados GeoRural

O GeoRural organiza o levantamento em três camadas relacionadas. Você pode implementar o modelo em GeoPackage ou PostGIS. Para guardar levantamentos anteriores, use as camadas auxiliares `hist_vertice`, `hist_limite` e `hist_parcela`.

### Classe Vértice

A camada `vertice` armazena os pontos que definem o perímetro do imóvel, com seus códigos, métodos de posicionamento e precisões.

| Campo | Tipo | Domínio ou valores |
|---|---|---|
| `sigma_x` | `REAL` | — |
| `sigma_y` | `REAL` | — |
| `sigma_z` | `REAL` | — |
| `indice` | `INT` | — |
| `metodo_pos` | `TEXT(4)` | PG1 a PG9, PT1 a PT9, PA1 a PA3, PS1 a PS4, PB1 e PB2 |
| `tipo_verti` | `TEXT(4)` | M, P, V |
| `vertice` | `TEXT(12)` | — |
| `qrcode` | `TEXT(40)` | — |

### Classe Limite

A camada `limite` representa os trechos que separam a parcela das áreas vizinhas e identifica os confrontantes.

| Campo | Tipo | Domínio ou valores |
|---|---|---|
| `tipo` | `TEXT(4)` | LA1, LA2, LA3, LA4, LA5, LA6, LA7, LN1, LN2, LN3, LN4, LN5, LN6 |
| `confrontan` | `TEXT(254)` | — |
| `cns` | `TEXT(200)` | — |
| `matricula` | `TEXT(100)` | — |
| `qrcode` | `TEXT(40)` | — |

### Classe Parcela

A camada `parcela` representa o polígono do imóvel e reúne os dados de identificação, registro e localização.

| Campo | Tipo | Domínio ou valores |
|---|---|---|
| `nome` | `TEXT(254)` | — |
| `nat_serv` | `INT` | 1 – Particular<br>2 – Contrato com Administração Pública |
| `pessoa` | `INT` | 1 – Física<br>2 – Jurídica |
| `cpf_cnpj` | `TEXT(20)` | — |
| `denominacao` | `TEXT` | — |
| `situacao` | `INT` | 1 – Imóvel Registrado<br>2 – Área Titulada não Registrada<br>3 – Área não Titulada |
| `natureza` | `INT` | 1 – Assentamento<br>2 – Assentamento Parcela<br>3 – Estrada<br>4 – Ferrovia<br>5 – Floresta Pública<br>6 – Gleba Pública<br>7 – Particular<br>8 – Perímetro Urbano<br>9 – Terra Indígena<br>10 – Terreno de Marinha<br>11 – Terreno Marginal<br>12 – Território Quilombola<br>13 – Unidade de Conservação |
| `sncr` | `TEXT(20)` | — |
| `matricula` | `TEXT(50)` | — |
| `cod_cartorio` | `TEXT(30)` | — |
| `data` | `DATE` | — |
| `qrcode` | `TEXT(40)` | — |
| `municipio` | `TEXT` | Municípios do Brasil (IBGE) |
| `uf` | `TEXT` | UFs (IBGE) |

## Vídeos

As demonstrações foram gravadas em versões anteriores. Alguns nomes e opções da interface mudaram.

- [Consultar a base do INCRA](https://user-images.githubusercontent.com/88212377/161190002-e3f211bd-a337-4f4a-9632-25ff67b07eb1.mp4)
- [Converter CSV em PointZ](https://user-images.githubusercontent.com/88212377/161395789-9c55d2d3-3e60-4a2e-92b9-a16a204a87c5.mp4)
- [Alimentar a camada de vértices](https://user-images.githubusercontent.com/88212377/161395699-088309e5-d25b-4745-926e-0edddc37b091.mp4)
- [Baixar o modelo ODS](https://user-images.githubusercontent.com/88212377/161395839-00643672-4ff0-4336-aba4-6edcd1459612.mp4)
- [Gerar TXT para a planilha](https://user-images.githubusercontent.com/88212377/161395898-a09d962e-33a8-4da9-a3b2-c9f06eb5b403.mp4)
- [Conhecer o banco de dados GeoRural](https://user-images.githubusercontent.com/88212377/161396633-24f01f9c-a15b-46c8-84db-c4a6acd49a27.mp4)

## Desenvolvimento e suporte

Consulte o [mapa do código e das 14 ferramentas](ESTRUTURA.md) para localizar os scripts, as classes e os módulos auxiliares. Para [relatar um problema](https://github.com/OpenGeoOne/GeoINCRA/issues), informe as versões do GeoINCRA e do QGIS, o sistema operacional, os passos para reproduzir o erro e o trecho relevante do log. Remova dados pessoais e informações dos imóveis antes de compartilhar exemplos.

## Colaboradores

<a href="https://georondonia.ifro.edu.br/"><img src="https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcQ54YGX5pspl-DbSUaCVxV2-Vupsct5M64kRVbbTl1X8kjmRG4dnxhJuDk&s=10" height="65" alt="Projeto GeoRondônia"></a>
<a href="https://www.instagram.com/abeca.pe/"><img src="https://user-images.githubusercontent.com/25651083/178548305-85664a78-1dcc-4fda-9a07-af450480a32d.jpg" height="65" alt="ABECA-PE"></a>
<a href="https://sites.google.com/view/labat/01"><img src="https://user-images.githubusercontent.com/25651083/179381253-1805dd57-1bf7-4eb4-9608-c2fb0bd4c93b.jpg" height="65" alt="DECart-UFPE"></a>
<a href="https://www.acgeoengenharia.com.br/"><img src="https://user-images.githubusercontent.com/88212377/161191725-f37650ff-1fba-4cae-8145-af45f1c599d1.jpg" height="65" alt="ACGEO Engenharia"></a>

## Autores

[Tiago Prudencio](https://www.linkedin.com/in/tiago-prudencio-a665a7203/) e [Leandro França](https://www.linkedin.com/in/leandro-fran%C3%A7a-93093714b/)

## Curso GeoINCRA no QGIS

Aprenda a organizar os dados do levantamento no GeoRural, trabalhar com vértices e limites e preparar a planilha do SIGEF no **curso GeoINCRA no QGIS**, da GeoOne.

[![Curso GeoINCRA no QGIS, da GeoOne](https://user-images.githubusercontent.com/88212377/161396191-32d9775a-d877-4eed-b8d1-61f07caf4af8.jpg)](https://geoone.com.br/pvgeoincra2/)

**[Conheça o curso GeoINCRA no QGIS](https://geoone.com.br/pvgeoincra2/)**
