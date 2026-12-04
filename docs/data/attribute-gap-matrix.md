# Matriz de atributos disponíveis e lacunas — GeoINFRA

**Atualização:** 04/12/2026
**Uso:** orientar auditoria de fontes e requisitos do modelo; esta matriz não presume que todos os campos listados estejam disponíveis publicamente.

## 1. Dutoviário — camada EPE de gasodutos de transporte

| Informação | Situação na camada identificada | Relevância | Lacuna/ação |
|---|---|---|---|
| Geometria linear | Declarada e visualizada | Localização e triagem de corredores | Validar topologia, completude e precisão |
| Nome/ID | Campos identificados | Identificação e rastreabilidade | Confirmar estabilidade do ID entre edições |
| Categoria | Campo identificado | Distinguir existente, previsto, indicativo e autorizado | Confirmar semântica e data de status |
| Diâmetro | Campo identificado | Triagem dimensional | Confirmar unidade, nulos e significado |
| Extensão | Campo identificado | Triagem de comprimento | Comparar com comprimento derivado da geometria |
| Origem/destino | Campos identificados | Conectividade indicativa | Validar se são instalações, municípios ou referências administrativas |
| Pressão máxima | Campo identificado | Contexto de operação | Não equivale a pressão de projeto ou condição segura para CO₂ |
| Transportadora | Campo identificado | Identificar operador | Confirmar entidade e período de validade |
| Material/espessura | Não confirmados na camada auditada | Integridade e compatibilidade | Buscar outras fontes ou consulta ao operador |
| Capacidade disponível | Não confirmada | Dimensionamento e roteamento | Buscar dados operacionais específicos |
| Idade/inspeção/integridade | Não confirmadas | Requalificação | Necessita dados de engenharia/operador |

## 2. CO₂ e contaminantes

| Parâmetro | Unidade possível (aprovar convenção) | Uso | Fonte/decisão pendente |
|---|---|---|---|
| Fração molar de CO₂ | fração molar ou % mol | Composição | Baseline e fonte técnica |
| Contaminantes | fração molar, % mol ou ppm | Fase, corrosão e especificação | Lista e limites por cenário |
| Pressão | bar ou MPa | Estado e energia | Condições de contorno |
| Temperatura | K ou °C | Propriedades | Condições de contorno |
| Vazão mássica | kg/s ou t/h | Dimensionamento | Perfil e demanda de projeto |
| Densidade/viscosidade | kg/m³; Pa·s | Cálculo hidráulico | Equação de estado/método |
| Fase | classificação com critério | Separar cenários gasosos/densos | Envelope operacional aprovado |

## 3. Outros modais

| Modal | Geometria básica | Atributos operacionais a levantar | Conexão intermodal necessária |
|---|---|---|---|
| Rodoviário | SNV DNIT `202610A`: 7.685 trechos (WFS); segmentos de concessão em serviços ANTT/Infra | classes, limites de peso/dimensão, pontes, restrições a perigosos, pedágios e situação operacional | acessos a instalações de carga/descarga; não inferir conectividade apenas por proximidade |
| Ferroviário | malha ANTT anunciada; camadas auxiliares de linhas, pátios e terminais | bitola, rampas, raio, sinalização, circulação de perigosos, composição e capacidades | chave validada entre geometria, trechos da Declaração e pátios/terminais ainda ausente |
| Aquaviário interior | DNIT SNV aquaviário: 75 feições; ANTAQ VEN 2022: 313 linhas | profundidade e unidades, calado, sazonalidade, restrições, operação de eclusas | identificar instalações de transferência e disponibilidade sazonal |
| Portuário | ANTAQ Instalações Portuárias: 1.179 pontos | situação da outorga e operação, administração, profundidade, movimentação/capacidade de granéis líquidos | acesso terrestre/aquaviário, berços, armazenamento e transbordo; outorga não comprova operação |

## 4. Economia

Todo item de custo precisa conter valor, unidade, moeda, ano-base, região, escala, fonte, página/tabela, fronteira de escopo, normalização e incerteza. Nenhum benchmark deve ser inserido sem esses campos.

## 5. Evidências e lacunas confirmadas no Lote 4

- **Rodovias:** `GetCapabilities`/`DescribeFeatureType` do WFS DNIT
  `vgeo:vw_snv_rod` responderam; há 343.892 registros sem filtro e 7.685 para
  `Versao_SNV='202610A'`. O segundo número é somente o subconjunto versionado,
  não o total da malha. `dt_ini` é declarado como `xsd:date`, mas sua semântica
  não está documentada. `startIndex` falhou sem ordenação por ausência de
  chave primária; a tentativa com `sortBy=id_snv` falhou com
  `ClassCastException`, então a paginação não foi reproduzida. A camada federal
  Infra `202601A` (referência 2025) é um espelho anterior.
- **Concessões rodoviárias:** o conjunto tabular ANTT tem 434 registros,
  licença indicada como CC BY e intervalos de BR/km, concessionária, direção
  e ano PNV/SNV; não tem geometria nem chave estável de junção confirmada. A
  camada linear hospedada pela Infra S.A. contém 3.922 feições na versão de
  amostra `202501A`; não substitui o WFS atual do DNIT.
- **Ferrovias:** a planilha EFC da Declaração de Rede 2025 inclui código/nome
  de pátio, extremidades de segmento, linha e faixas de km, além de atributos
  de bitola, rampa, raio, sinalização, tráfego perigoso e capacidade. São
  campos candidatos, não chaves geográficas confirmadas. A página ANTT lista
  Shapefile (06/03/2026) e dicionário (09/10/2026); consultas de download dos
  dois retornaram 403. Nenhuma junção planilha-geometria foi confirmada. Uma
  amostra da camada Infra/ANTT de 2024 contém “Sem Tráfego”; isso não prova
  situação atual de cada trecho.
- **Hidrovias e portos:** a VEN 2022 local tem 313 linhas EPSG:4674, 313
  `idhidrovia` distintos e nenhuma geometria inválida. Os campos de velocidade,
  extensão e profundidades existem, mas as unidades, o método de cálculo e a
  vigência operacional não estão documentados no QMD/XLSX. O ZIP ANTAQ de
  instalações tem 1.179 pontos EPSG:4674 e nenhuma geometria inválida; na
  comparação integral, 63 dos 1.162 pares de coordenadas interpretáveis
  divergem da geometria em mais de 100 m, 30 em mais de 1 km e 10 em mais de
  10 km. Os IDs 300424/300425 parecem ter coordenadas quase trocadas. Dos 60
  pontos fora do envelope exploratório, 59 são prováveis referências
  internacionais e um permanece inconclusivo. Nenhuma feição foi corrigida.
  Os serviços espelhados pela Infra apresentam contagens e/ou CRS distintos.
- **Licenças e operação:** os serviços ArcGIS da Infra S.A. não informam
  licença nos metadados examinados; as camadas não comprovam capacidade,
  restrições operacionais ou aptidão para granéis líquidos/CO₂. Os termos
  gerais dos portais ANTT/ANTAQ não foram tratados como confirmação de licença
  específica de cada arquivo.
- **ANP:** os testes WMS e WFS realizados em 2026-12-03 responderam HTTP 403.
  Nenhuma tentativa de contornar o bloqueio ou de transferir registros
  confidenciais foi feita.

As URLs, parâmetros e limites de cada evidência estão em
[`multimodal-source-audit.md`](./multimodal-source-audit.md).
