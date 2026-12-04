# Auditoria de fontes geoespaciais multimodais — Lote 4

**Consulta:** 2026-12-04  
**Escopo:** fontes públicas brasileiras de rodovias, ferrovias, hidrovias,
portos, terminais, nós logísticos e dutovias.  
**Método:** consulta de metadados, contagens e amostras limitadas (até cinco
feições por consulta quando possível), inspeção de arquivos pequenos e
verificação de proveniência/licença. Foram adquiridos somente dois ZIPs
vetoriais pequenos da ANTAQ e uma planilha XLSX da ANTT, relacionados abaixo;
não foram baixados conjuntos volumosos. Não foram realizadas análises de
conectividade, validação operacional ou compatibilidade com CO₂.

Questões ainda abertas, responsáveis por seu encerramento e evidências
necessárias estão no [registro central de pendências](./pending-source-investigations.md).

## Como interpretar os estados

- **DESCOBERTO:** fonte identificada, ainda sem exame suficiente.
- **INSPECIONADO:** metadados/schema examinados; não implica consulta de dados.
- **TESTADO:** resposta, contagem ou amostra reproduzida no escopo descrito.
- **VALIDADO:** qualidade, semântica, atualização e reutilização avaliadas para
  um uso definido.
- **PENDENTE:** informação essencial não confirmada.

**Nenhuma das fontes abaixo está VALIDADA como rede operacional ou apta a
transportar CO₂.** “HTTP 200”, camada visível, existência de outorga ou uma
amostra bem formada não comprovam completude, conectividade, operação,
capacidade, navegabilidade nem compatibilidade de engenharia.

## 1. Fontes primárias e oficiais

| Modal / fonte (`source_id`) | Produtor → publicador | Endpoint específico / camada | Geometria, CRS, contagem e identificadores | Publicação / referência / formato | Licença, teste e lacunas |
|---|---|---|---|---|---|
| Rodoviário — DNIT SNV, versão identificada (`dnit-snv-rodovias-202610a`) | DNIT → DNIT GeoServer | [WFS](https://servicos.dnit.gov.br/dnitgeo/geoserver/ows), `vgeo:vw_snv_rod` | `MultiCurve` linear, EPSG:4674; 343.892 registros em todas as versões e 7.685 em `202610A`; campos `id_snv`, `Codigo_SNV`, BR/UF, km, extensão, administração e superfície. Estabilidade de IDs não verificada. | `dt_ini=2026-10-21` observado para `202610A`; publicação separada e ordenação de todas as versões não confirmadas. WFS 2.0.0, GeoJSON e SHAPE-ZIP anunciados. | Licença não declarada no serviço. **TESTADO:** `GetFeature` com `resultType=hits`, filtro de versão e amostra de cinco. Inclui registros federais e estaduais; não comprova topologia, situação operacional nem restrições rodoviárias. |
| Rodoviário — concessões ANTT (`antt-trechos-concedidos`) | ANTT → ANTT / dados.gov.br | [Dataset](https://dados.antt.gov.br/dataset/trecho-concedido); API de amostra: `https://dados.antt.gov.br/api/3/action/datastore_search?resource_id=916c7db5-4327-43a2-874c-f3ad293548cb&limit=5` | Tabela sem geometria, 434 registros no recurso consultado; campos incluem concessionária, BR, UF, km inicial/final, direção/sentido e ano PNV/SNV. Chave espacial estável não confirmada. | Metadado do recurso modificado em 2026-09-28; os anos de referência observados na amostra incluem 2009 e 2019. CSV/JSON. | CC BY indicada no catálogo. **TESTADO:** consulta reproduzida e cinco registros examinados. Complementa atributos de concessão; não é uma rede espacial atual nem fornece restrições físicas completas. |
| Ferroviário — malha ANTT anunciada para 2026 (`antt-malha-ferroviaria-2026`) | ANTT → ANTT | [Página da Declaração de Rede 2025](https://www.gov.br/antt/pt-br/assuntos/ferrovias/declaracao-de-rede/declaracao-de-rede-2025); [arquivo Shapefile](https://www.gov.br/antt/pt-br/assuntos/ferrovias/declaracao-de-rede/declaracao-de-rede-2025/shapefile-mar-2026.zip/view); [dicionário PDF](https://www.gov.br/antt/pt-br/assuntos/ferrovias/declaracao-de-rede/declaracao-de-rede-2025/shapefile-dicionario-de-dados.pdf/view) | Não verificados: CRS, geometria, feições, atributos e IDs, pois nenhum conteúdo espacial foi obtido. | Página publicada em 11/03/2025 e atualizada em 09/10/2026; Shapefile modificado em 06/03/2026 (~26 MB); dicionário PDF modificado em 09/10/2026 (221 KB). | A página exibe CC BY-ND 3.0; licença específica dos arquivos não confirmada. O teste anterior do Shapefile retornou 403/ZIP parcial; consulta ao download do dicionário também retornou 403. Nenhuma restrição foi contornada nem houve repetição de download do Shapefile. |
| Ferroviário — Declaração de Rede, planilha EFC 2025 (`antt-declaracao-rede-2025-efc`) | ANTT/SUFER → ANTT | [Planilha EFC 2025](https://www.gov.br/antt/pt-br/assuntos/ferrovias/declaracao-de-rede/declaracao-de-rede-2025/declaracao-de-rede-2025-efc-1.xlsx/view) | Tabelas não espaciais, sem CRS/geometria. `Pátios` contém `Pátio` e `Código`; `Entre Pátios`, `Linha`, `Segmento`, `Pátio A/B`; `Entre Trechos`, linha e faixas de km; `Terminais`, pátio de referência e terminal. | Publicação da Declaração: 11/03/2025; planilha modificada em 14/03/2025. XLSX, 50.473 bytes. | Inclui atributos técnicos e capacidades declaradas na planilha, mas não geometria. `Código`, nome de pátio, linha e km são apenas candidatos; nenhum campo foi confirmado como chave comum com a malha espacial. Termos da página não confirmam licença específica do arquivo. |
| Ferroviário — material rodante ANTT (`antt-material-rodante`) | ANTT → ANTT / dados.gov.br | [Dataset](https://dados.antt.gov.br/dataset/material-rodante) | Dados tabulares; geometria/CRS não se aplicam. Recursos de vagões de 14,8 MB (CSV) e ~52 MB (JSON) identificados; contagem e schema completo não reproduzidos nesta etapa. | Recurso modificado em 2026-03-04; referência por confirmar. CSV/JSON. | CC BY indicada no catálogo. **INSPECIONADO:** metadados; arquivos não baixados. Pode complementar informação de material rodante, mas não permite inferir capacidade operacional de rota. |
| Portuário — Instalações Portuárias ANTAQ 2025 (`antaq-instalacoes-portuarias-2025`) | ANTAQ → ANTAQ | [Página oficial](https://www.gov.br/antaq/pt-br/central-de-conteudos/informacoes-geograficas); [ZIP direto](https://www.gov.br/antaq/pt-br/central-de-conteudos/Instalaesporturias06052025.zip/@@download/file) | Shapefile de pontos, EPSG:4674, 1.179 feições e 32 atributos. `idi_tuaria`/`cdi_tuaria` têm uma duplicata; `idseq` é zero em todas as linhas. | Página modificada em 06/05/2025; conjunto indicado como atualizado em maio de 2025. SHP/DBF/SHX/PRJ dentro de ZIP. | **TESTADO integralmente em cópia local:** sem geometrias nulas, vazias ou inválidas; 63 divergências >100 m entre coordenadas tabulares e geometria. 60 pontos fora do envelope exploratório; 59 prováveis referências internacionais e um inconclusivo. CC BY-ND 3.0 consta no rodapé geral, mas a licença específica do arquivo não foi confirmada. |
| Aquaviário — Vias Interiores Economicamente Navegadas 2022 (`antaq-ven-2022`) | ANTAQ → ANTAQ | [Página oficial](https://www.gov.br/antaq/pt-br/central-de-conteudos/informacoes-geograficas); [ZIP VEN 2022](https://www.gov.br/antaq/pt-br/central-de-conteudos/SHP_VEN2022completo.zip/@@download/file) | Linhas, EPSG:4674, 313 feições e 26 atributos; `idhidrovia` único nas 313 feições; `idseq` constante em zero e `idantaq` repetido/nulo. | Referência/edição 2022; página modificada em 06/05/2025. SHP em ZIP. | **TESTADO integralmente em cópia local:** sem geometrias nulas, vazias ou inválidas. O QMD não documenta metadados; o XLSX não define unidades para velocidade, extensão ou profundidade. Licença específica do arquivo não confirmada. Não equivale à rede SNV do DNIT. |

### Relação entre a Declaração de Rede EFC e a geometria

A planilha EFC local tem sete abas. Em `Pátios`, os melhores candidatos a
identificação são `Pátio` e `Código` (ex.: `QAL`), além de `Linhas de
Referência`. `Entre Pátios` descreve `Ferrovia`, `Ano`, `Linha`, `Segmento`,
`Pátio A` e `Pátio B`, mas não apresenta um identificador espacial de segmento
que tenha sido confirmado. `Entre Trechos` usa linhas e faixas de km; `Terminais`
usa `Pátio de Referência` e `Terminal`. Esses nomes/códigos só seriam chaves se
o dicionário e os atributos da geometria oficial confirmassem a mesma semântica
e unicidade. O shapefile e seu PDF de dicionário não puderam ser lidos (403),
portanto nenhum vínculo foi testado e nenhuma junção foi executada. As tabelas
da EFC permanecem úteis como atributos declarados, não como rede espacial.

### Auditoria integral dos arquivos locais ANTAQ

Os dois ZIPs locais passaram `ZipFile.testzip()` e contêm `.shp`, `.shx`,
`.dbf` e `.prj`. O ZIP de instalações também contém KML, QMD e XLSX, mas não
`.cpg` nem arquivo de licença; o QMD não contém metadados descritivos. O ZIP
VEN contém `.cpg`, KML, QMD e XLSX, mas também não contém arquivo de licença.
Os arquivos originais não foram alterados.

| Arquivo | SHA-256 | Feições / geometria / CRS | Qualidade e identificadores |
|---|---|---|---|
| `antaq-instalacoes-portuarias-2025.zip` | `79E28332BDD031388A6F2305E4F1E2E741C057A64A63724EA4278F78A040FB63` | 1.179 Point, EPSG:4674, extensão `[-123.083332, -39.438889, 144.918332, 59.913888]`; 32 atributos | 0 geometrias nulas/vazias/inválidas. `idi_tuaria=300232` e `cdi_tuaria=BRAM021` aparecem em dois registros (ATEM Manaus/TNA ATEM Manaus); `idseq=0` nas 1.179 feições. |
| `antaq-ven-2022.zip` | `A324B2AF08D9FDEA9EE45FCD20116A95851F39223EFCA97D4FB9B5D9C8738A2B` | 313 LineString, EPSG:4674, extensão `[-72.854586, -32.103936, -47.484759, 1.821105]`; 26 atributos | 0 geometrias nulas/vazias/inválidas. `idhidrovia` tem 313 valores distintos; `idseq=0` nas 313 feições; `idantaq` tem 20 nulos e valores repetidos. |

Na camada de instalações, os campos `cidade` e `estado` estão nulos em 798
registros; `latitude` e `longitude` estão nulos em 17. Entre os 1.162 pares
tabulares interpretáveis, 1.099 diferem da geometria em até 100 m, 63 diferem
em mais de 100 m, 30 em mais de 1 km e 10 em mais de 10 km. Os IDs 300424 e
300425 apresentam coordenadas tabulares quase trocadas entre as duas feições;
isso é evidência de inconsistência, não autorização para corrigir nenhum dos
valores. Outros casos com diferenças grandes também requerem verificação junto
à ANTAQ. A auditoria preserva geometria e atributos originais.

O envelope exploratório usado para identificar ocorrências fora do Brasil é
`[-75,-35,-25,10]` (longitude mínima, latitude mínima, longitude máxima,
latitude máxima), não um limite territorial oficial. As 60 feições selecionadas
por esse critério são todas do tipo `Porto Internacional` e têm `cidade`/`estado`
nulos: 59 são classificadas como **prováveis nós de referência internacionais**
com base nos atributos do próprio arquivo (`tipo`, `cdi_tuaria` e `nome`), sem
validação externa das coordenadas nem confirmação de outorga/operação. O
registro `USMSY` (“New Orleans International Apt”) é **inconclusivo** porque o
nome sugere aeroporto enquanto `tipo` diz “Porto Internacional”. Nenhuma
feição foi removida ou alterada; os 60 registros constam no JSON local abaixo
com IDs, coordenadas tabulares e geométricas, demais atributos disponíveis,
classificação e justificativa.

O campo `vel_cional` da VEN contém valores de 5 a 25; `extensao`, 0,3135 a
592,6528; `pro_de_min`, 0,3 a 12; e `pro_de_max`, 1 a 22. Esses são somente
valores/faixas observados: nem o QMD nem o XLSX examinado documentam as
unidades, o método de cálculo ou a vigência operacional. A classificação
“Navegável” ou a geometria não demonstram navegabilidade atual.

A página da ANTAQ declara no rodapé que o conteúdo do site está sob CC BY-ND
3.0; não foi localizada licença específica para nenhum dos dois ZIPs. Por isso,
os atributos por feição do relatório reproduzível não foram incorporados a
documentos versionados.

Auditoria executável e relatório local (o diretório de saída é ignorado pelo
Git):

```powershell
$env:PYTHONPATH = "src"
python scripts/audit_antaq_archives.py --output data/interim/lote4/antaq-audit-report.json
```

O JSON contém inventário dos membros, hashes, componentes, schema/tipos,
contagens, geometrias, IDs nulos/duplicados, estatísticas e os 60 casos fora do
envelope. As dependências geoespaciais já declaradas no extra `geo` são
necessárias para executar a auditoria.

### Parâmetros de reprodução — DNIT

Endpoint WFS:

```text
https://servicos.dnit.gov.br/dnitgeo/geoserver/ows
```

Consulta de contagem da versão identificada:

```text
service=WFS&version=2.0.0&request=GetFeature
&typeNames=vgeo:vw_snv_rod&resultType=hits
&CQL_FILTER=Versao_SNV%3D%27202610A%27
```

A consulta equivalente sem `CQL_FILTER` retorna 343.892 registros; a filtrada,
7.685. A amostra de cinco foi solicitada com `count=5` e saída GeoJSON.
Os números são resultados do serviço na data da consulta, não uma afirmação de
feições únicas/estáveis entre versões.

Em 04/12/2026, `GetCapabilities` e `DescribeFeatureType` para
`vgeo:vw_snv_rod` responderam HTTP 200; o CRS padrão é EPSG:4674 e
`Versao_SNV` é `xsd:string`. `dt_ini` é declarado como `xsd:date`, mas o
serviço não fornece definição semântica; portanto não se conclui que seja
início de vigência ou data de atualização. O abstract da camada está vazio.

O total 343.892 é a resposta sem filtro, combinando registros/versões da
camada; 7.685 é somente a contagem de feições que satisfazem
`Versao_SNV='202610A'`, não a contagem geral da malha. A evidência confirma a
existência dessa versão filtrada, mas não permite ordenar todas as versões
para provar que nenhuma posterior esteja publicada. A consulta limitada
com `startIndex=0`/`5` e `count=5` falhou com “Cannot do natural order without
a primary key”; a tentativa ordenada por `id_snv` falhou com
`ClassCastException`. Não foi possível confirmar paginação nem consistência
entre páginas. As consultas de `resultType=hits` são contagens, não downloads
de geometrias.

## 2. Serviços e camadas secundárias do ONTL/Infra S.A.

O [Mapa ONTL/Infra S.A.](https://geo.infrasa.gov.br/portal/apps/experiencebuilder/experience?id=d632b21b571f420593c1c7f9a0fd944f)
expõe serviços vetoriais. As camadas abaixo são entradas individualizadas
para inspeção; quando os metadados apontam DNIT, ANTT ou ANTAQ, são espelhos,
recortes ou derivações desses produtores, não fontes independentes.
As camadas foram consultadas em endpoints REST; a presença no item de mapa
indica integração/configuração visual, não validação no navegador.

| Modal / camada | Produtor → publicador; endpoint / ID | Geometria, CRS, contagem e data de referência | Teste e limitações |
|---|---|---|---|
| Rodoviário federal (`infra-dnit-rodovias-federais-202601a`) | DNIT → Infra S.A.; [Rodovias Federais FeatureServer/0](https://geo.infrasa.gov.br/server/rest/services/Hosted/Rodovias_Federais/FeatureServer/0) | Sublayer `Rodovias Federais`, 7.655 Polyline, EPSG:4674; campos `id_trecho_`, `vl_codigo`, BR/UF, km, `versao_snv`. Amostra `202601A` (referência 2025). | **TESTADO**, amostra de cinco. Espelho do SNV; anterior ao `202610A` observado no DNIT. |
| Rodoviário estadual (`infra-rodovias-estaduais`) | Produtor não identificado; Infra S.A.; [FeatureServer/0](https://geo.infrasa.gov.br/server/rest/services/Hosted/Rodovias_Estaduais/FeatureServer/0) | 28.094 linhas, EPSG:4674; referência não informada. | Contagem reproduzida; sem amostra de atributos. Produtor, atualização, licença e cobertura estadual pendentes. |
| Rodoviário concedido (`infra-antt-concessoes-rodoviarias`) | ANTT → Infra S.A.; [Concessões Rodoviárias FeatureServer/0](https://geo.infrasa.gov.br/server/rest/services/Hosted/Concess%C3%B5es_Rodovi%C3%A1rias/FeatureServer/0) | Sublayer `Concessões Rodoviárias`, 3.922 Polyline, EPSG:4674; campos `id_trecho_`, `vl_codigo`, BR/UF, km, `versao_snv`, concessionária e esfera. Amostra `202501A`. | **TESTADO**, amostra de cinco. Metadados atribuem a fonte à ANTT; versão observada não é 2026. O WebMap referencia `/FeatureServer/35`, que responde JSON ArcGIS com erro 404 “Layer not found”; `/0` é o sublayer consultável. `licenseInfo` vazio. |
| Ferroviário concedido (`infra-antt-ferrovias-concedidas-2024`) | ANTT (Declaração de Rede 2024 segundo os metadados) → Infra S.A.; [FeatureServer/13](https://geo.infrasa.gov.br/server/rest/services/Hosted/Concess%C3%B5es_ferrovi%C3%A1rias_em_Opera%C3%A7%C3%A3o/FeatureServer/13) | Sublayer `Concessões ferroviárias`, 1.545 Polyline; WKID 102100 e `latestWkid=3857` (Web Mercator). Campos incluem `numerosequ`, `int_idgeo`, `vhr_ferrov`, `vhr_nomeli`, pátios inicial/final e tráfego crescente/decrescente. | **TESTADO**, amostra de cinco. Campo de tráfego inclui “Sem Tráfego”; não comprova operação atual em cada segmento. Sem chave confirmada para a Declaração 2025. |
| Ferroviário sem tráfego (`infra-antt-ferrovias-sem-trafego`) | Produtor não confirmado; Infra S.A.; [FeatureServer/1](https://geo.infrasa.gov.br/server/rest/services/Hosted/Trechos_ferrovi%C3%A1rios_sem_tr%C3%A1fego/FeatureServer/1) | 502 linhas; WKID 102100; referência não informada. | Contagem reproduzida; camada aparenta ser subconjunto/derivação da anterior. Não contabilizar como fonte independente nem tratar como status operacional atual sem documentação. |
| Pátios ferroviários (`infra-antt-patios-ferroviarios`) | Produtor/data não confirmados; Infra S.A.; [FeatureServer/18](https://geo.infrasa.gov.br/server/rest/services/Hosted/Patios_Ferroviarios/FeatureServer/18) | 2.110 pontos; WKID 102100. | Contagem reproduzida; atributos e relações com trechos requerem inspeção. `licenseInfo` não preenchido. |
| Terminais ferroviários de contêiner (`infra-antt-terminais-ferroviarios`) | ANTT e complementações/ajustes atribuídos à Infra S.A.; [FeatureServer/28](https://geo.infrasa.gov.br/server/rest/services/Hosted/Terminais_de_Conteiner/FeatureServer/28) | 47 pontos, EPSG:4674. | Contagem e descrição inspecionadas; descrição admite inclusão/reposicionamento de feições. Não representa inventário original intacto da ANTT nem comprova capacidade de CO₂. |
| Empreendimentos ferroviários (`infra-empreendimentos-ferroviarios`) | Infra S.A.; [FeatureServer/54](https://geo.infrasa.gov.br/server/rest/services/Hosted/FERROVIARIOS_INFRASA/FeatureServer/54) | 181 linhas; WKID 102100; campos incluem bitola/situação. | Contagem reproduzida. Empreendimento/planejamento não equivale a trecho construído ou operacional. |
| Aquaviário — hidrovias (`infra-hidrovias-dnit-antaq`) | DNIT/ANTAQ, organizado pelo BIT → Infra S.A.; [Malha Hidroviária FeatureServer/0](https://geo.infrasa.gov.br/server/rest/services/Hosted/Malha_Hidrovi%C3%A1ria/FeatureServer/0) | Sublayer `Malha Hidroviária`, 933 Polyline, EPSG:4674; `idhidrovia`, nome, tipo, extensão, classificação, rio e origem/destino. | **TESTADO**, metadado descreve o arquivo como ilustração da localização das hidrovias. Atributos se sobrepõem à VEN, mas escopo/contagem são diferentes; não comprova navegabilidade atual. Licença não declarada. |
| Portuário — instalações (`infra-instalacoes-portuarias-antaq`) | ANTAQ → Infra S.A.; [Instalações portuárias FeatureServer/0](https://geo.infrasa.gov.br/server/rest/services/Hosted/Instala%C3%A7%C3%B5es_portu%C3%A1rias/FeatureServer/0) | Sublayer `Instalações Portuárias`, 696 Point, EPSG:4326; campos `nome`, `tipo`, `uf`, `municipio`, `hidrovia`, `situacao`, `gestao`, `idi_tuaria`, `cdi_tuaria`. | **TESTADO**, amostra de cinco. Contagem, CRS e schema diferem do ZIP ANTAQ de 1.179 pontos/EPSG:4674; a primeira amostra compartilha identificador. Item menciona atualização trimestral, sem data de referência precisa. Não tem capacidade de granéis líquidos nos campos consultados; `licenseInfo` vazio. |
| Eclusas (`infra-eclusas-antaq`) | Dados textuais atribuídos à ANTAQ, espacialização publicada pela Infra; amostra contém `fonte=DNIT/LabTrans`; [Eclusas FeatureServer/0](https://geo.infrasa.gov.br/server/rest/services/Hosted/Eclusas/FeatureServer/0) | Sublayer `Eclusas`, 8 Point, EPSG:4326; campos `ideclusa`, nome, dimensões, situação, quantidade de câmaras, fonte e município/UF. | **TESTADO** por contagem/amostra. Proveniência conflitante com a camada DNIT `vgeo:daq_eclusas_opr` (também 8); dimensões existem, mas operação, disponibilidade e licença não foram validadas. |
| Cabotagem (`infra-cabotagem-ontl`) | Produtor/data/licença não identificados; Infra S.A.; [FeatureServer/55](https://geo.infrasa.gov.br/server/rest/services/Hosted/Cabotagem/FeatureServer/55) | 212 linhas, WKID 102100. | **TESTADO** por contagem/amostra; descrição caracteriza rota ilustrativa. Não tratar como rota navegada ou serviço operacional. |

Datas de modificação dos itens ArcGIS observadas (não equivalem à atualização
comprovada dos dados): rodovias federais 2026-01-26; concessões rodoviárias
2026-11-25; ferrovias concedidas 2025-12-30; hidrovias 2025-06-12; instalações
portuárias 2026-08-03; eclusas 2025-06-24. Para pátios, terminais, projetos,
rodovias estaduais e cabotagem, a data de referência/publicação não foi
confirmada.

### Camadas rodoviárias auxiliares e restrições

| Camada (`source_id`) | Endpoint / resultado | Campos e interpretação |
|---|---|---|
| Radar de velocidade (`infra-radar-velocidade`) | [FeatureServer/11](https://geo.infrasa.gov.br/server/rest/services/Hosted/Radar_de_Velocidade/FeatureServer/11); 704 pontos, EPSG:4674 | Schema inclui concessionária, BR/UF, km, situação, tipo de radar e velocidades de veículos leves/pesados. Não equivale a uma tabela completa de restrições legais de rota; produtor, referência, data e licença não confirmados. |
| Camada publicada como posto de pesagem (`infra-posto-pesagem-rotulo-incorreto`) | [FeatureServer/6](https://geo.infrasa.gov.br/server/rest/services/Hosted/Posto_de_pesagem_veicular/FeatureServer/6); 169 pontos, EPSG:4674 | **Divergência confirmada:** o WebMap a rotula “Posto de pesagem veicular”, mas o nome retornado pelo serviço é “Praça de Pedágio” e os campos incluem `praca_de_pedagio`. Não foi confirmada uma camada de postos de pesagem. |
| Painéis de mensagem variável (`infra-paineis-mensagem`) | [FeatureServer/9](https://geo.infrasa.gov.br/server/rest/services/Hosted/Painel_de_Mensagem_Variável/FeatureServer/9); 278 pontos, EPSG:4674 | Schema inclui BR/UF, km, concessionária, situação e data de inativação; não foi demonstrado feed em tempo real ou restrição de tráfego. |
| Postos PRF (`infra-postos-prf`) | [FeatureServer/8](https://geo.infrasa.gov.br/server/rest/services/Hosted/PRF/FeatureServer/8); 171 pontos, EPSG:4674 | Schema inclui nome do posto, BR/UF, km, situação e concessionária; não é fonte de restrições viárias. |
| CFTV (`infra-cftv-rodoviario`) | [FeatureServer/10](https://geo.infrasa.gov.br/server/rest/services/Hosted/CFTV/FeatureServer/10); 3.193 pontos, EPSG:4674 | Schema inclui localização rodoviária e situação; disponibilidade e atualização operacional não verificadas. |

Para as cinco camadas, metadados e contagens ArcGIS REST foram consultados,
mas não foi feita amostragem de atributos por feição, nem encontrada licença
ou data de referência. Os campos observados são pontos de apoio/monitoramento,
não uma camada validada de restrições para veículos com CO₂.

Em 04/12/2026, consultas ArcGIS REST limitadas reproduziram os nomes acima e
contagens `returnCountOnly=true`. `/Concessões_Rodoviárias/FeatureServer/35`
retornou HTTP 200 com erro ArcGIS `code=404, message="Layer not found"`; o
`/FeatureServer/0` retornou o sublayer `Concessões Rodoviárias` e 3.922 feições.
O endpoint `/Posto_de_pesagem_veicular/FeatureServer/6` retornou o nome
`Praça de Pedágio`, 169 pontos e o campo `praca_de_pedagio`, confirmando que o
rótulo do WebMap não identifica postos de pesagem. Nas respostas de camada
consultadas, `editingInfo.lastEditDate` não foi fornecido; datas de modificação
de itens de portal devem continuar separadas da data de referência dos dados.

Os metadados ArcGIS dos serviços Infra examinados não preencheram licença.
Tamanhos/URLs de transferência foram identificados, mas os arquivos não foram
baixados onde a reutilização não estava esclarecida.

## 3. Camadas históricas DNIT e fontes relacionadas

As camadas VGeo já usadas pelo mapa permanecem úteis como referência histórica,
mas não substituem edições atuais:

| Camada | Contagem / referência verificada | Resultado e limitações |
|---|---|---|
| `dnit-snv-rodovias` / `vgeo:vw_snv_rod` | 343.892 no serviço sem filtro; a visualização/camada usada anteriormente tinha referência 10/2022; 7.685 registros filtrados em `202610A` | Não confundir o conjunto multiversão com a contagem filtrada. `202610A` é a versão identificada, mas a ordenação de todas as versões/paginação não foi confirmada; não foi possível provar que não exista edição posterior. Distinguir rodovias federais/estaduais. |
| `dnit-dif-ferrovias` / `vgeo:vw_dif_ferrovias` | 2.093; referência 2020 | Dados históricos; schema/atualização operacional não equivalem à Declaração de Rede. |
| `dnit-snv-hidrovias` / `vgeo:vw_snv_aqa` | 75; referência 2022 | Rede hidrográfica/SNV, não prova navegabilidade. |
| `dnit-daqu-eclusas` / `vgeo:daq_eclusas_opr` | 8; referência 2022 | “OPR” no nome não substitui verificação operacional atual. |
| `epl-dnit-terminais` / `vgeo:vw_epl_terminais` | 739; referência 2018 | Inventário histórico; não valida existência, acesso ou capacidade presentes. |
| `antaq-dnit-espelho-portos` / `vgeo:vw_antaq_portos` | 548; espelho ANTAQ de 2021 | Camada distinta do SNV portuário (`vgeo:vw_snv_portos`, 214) e do arquivo primário ANTAQ de 2025 (1.179); amostra anterior apontou divergência entre coordenadas em atributos e geometria. |

O portal VGeo é publicado pelo DNIT e contém camadas de diferentes origens.
Espelhos Infra/ONTL de DNIT/ANTT/ANTAQ não devem ser somados como produtores
independentes. A fonte e o publicador de cada camada devem permanecer
explicitamente separados.

Outros itens oficiais identificados na página ANTAQ, ainda sem exame vetorial
nesta rodada: [Linhas de travessia outorgadas, maio de 2025](https://www.gov.br/antaq/pt-br/central-de-conteudos/Linhasdetravessias06052025.zip/@@download/file)
(SHP/KML); [fluxo de cabotagem TKU](https://www.gov.br/antaq/pt-br/central-de-conteudos/SHPTKU2023cabotagem.zip/@@download/file)
e [fluxo hidroviário TKU](https://www.gov.br/antaq/pt-br/central-de-conteudos/SHPTKUinterior2023.zip/@@download/file)
(séries de fluxo, não geometria operacional); [mapa de portos organizados](https://www.gov.br/antaq/pt-br/central-de-conteudos/PortosOrganizados.png)
e [mapa de terminais privados autorizados](https://www.gov.br/antaq/pt-br/central-de-conteudos/TerminaisPrivadosAutorizados.png)
(imagens, apenas visualização). CRS, contagens, campos, licença específica e
adequação dos itens ainda não foram examinados; classificam-se como
DESCOBERTOS/PENDENTES, não como fontes vetoriais testadas.

## 4. Dutoviário e acesso ANP

- **EPE WEBMAP (`epe-gasodutos-transporte`), camada 55:** evidência exploratória já registrada de 129
  feições consultadas e amostra de 25 examinada, geometria Polyline,
  EPSG:4674. Não se ampliou o escopo do teste nesta rodada. A camada oferece
  atributos cadastrais úteis para triagem, mas não prova estado operacional,
  integridade, capacidade disponível ou aptidão para CO₂.
- **ANP GeoMaps (`anp-pocos-sirgas`, `anp-pocos-sirgas-wfs`):** testes de WMS e WFS em 2026-12-03 retornaram HTTP 403.
  Nenhuma restrição foi contornada e nenhum registro confidencial foi
  transferido. Uma filtragem apenas no navegador não protege dados: uma
  consulta futura deve depender de camada pública dedicada ou filtro
  server-side oficialmente documentado; isso não foi comprovado aqui.

## 5. Aquisição controlada e integridade

Os três arquivos adquiridos permaneceram em `data/raw/lote4/`, sob a regra de
exclusão do Git. Não foram baixados conjuntos volumosos nem houve
extração/regravação dos arquivos originais.

| Arquivo local | Origem | Tamanho | SHA-256 | Situação |
|---|---|---:|---|---|
| `antaq-instalacoes-portuarias-2025.zip` | Página oficial ANTAQ, instalações portuárias | 518.623 bytes | `79E28332BDD031388A6F2305E4F1E2E741C057A64A63724EA4278F78A040FB63` | ZIP íntegro; shapefile inspecionado localmente. |
| `antaq-ven-2022.zip` | Página oficial ANTAQ, VEN 2022 | 710.326 bytes | `A324B2AF08D9FDEA9EE45FCD20116A95851F39223EFCA97D4FB9B5D9C8738A2B` | ZIP íntegro; shapefile inspecionado localmente. |
| `antt-declaracao-rede-2025-efc.xlsx` | Página oficial ANTT, Declaração de Rede 2025/EFC | 50.473 bytes | `84C9EEEDEA19FE61DF2DBC988010B6E7DB3134C7DC305F4121610B58F10F0B9D` | Planilha pequena inspecionada; sem geometria. |

Os hashes permitem identificar exatamente os arquivos consultados; não
representam aprovação de licença para redistribuição. A cópia parcial do
Shapefile ferroviário ANTT foi removida após falha de integridade. Amostras
EPE/ANP preexistentes não foram alteradas ou rebaixadas.

## 6. Melhor fonte por modalidade e sobreposições

- **Rodoviário:** usar o WFS DNIT `vgeo:vw_snv_rod` com filtro explícito por
  versão; `202610A` é a edição identificada, mas não foi possível confirmar
  que seja a mais recente devido à paginação não reproduzida. Complementar
  com o conjunto tabular de trechos concedidos da ANTT; não fazer junção
  espacial ou textual como se fosse uma chave confirmada. O serviço Infra de
  rodovias federais é espelho anterior (`202601A`/referência 2025).
- **Ferroviário:** a fonte prioritária é a geometria oficial ANTT, mas seu
  download está pendente por bloqueio técnico. A Declaração de Rede 2025 é
  essencial para atributos; não há chave validada ligando tabelas e linhas.
  As camadas Infra usam dados ANTT 2024, complementações ou recortes e não
  substituem o arquivo primário.
- **Aquaviário interior:** manter separadas a rede SNV do DNIT e a VEN ANTAQ
  2022. A camada Infra de 933 linhas é composta/organizada a partir de fontes
  DNIT/ANTAQ/BIT e não é uma terceira fonte independente.
- **Portuário:** priorizar o conjunto oficial ANTAQ de Instalações Portuárias,
  mantendo situação da outorga distinta da operação. A camada Infra com 696
  pontos é espelho com discrepâncias de contagem, CRS e geometria. Não há
  evidência suficiente de capacidade de granéis líquidos, acesso, berço ou
  aptidão para CO₂.
- **Nós ferroviários e industriais:** pátios/terminais Infra e terminais
  portuários são candidatos de inventário, mas exigem verificação da
  proveniência, acesso, capacidade e operação. Não foi identificada uma fonte
  nacional confirmada que relacione instalações industriais a capacidade de
  transferência de CO₂.
- **Dutoviário:** preservar a camada EPE como referência cartográfica
  exploratória. ANP permanece inacessível nos testes recentes; não expor
  dados cujo acesso não esteja autorizado.

Sobreposições principais: Rodovias Federais Infra ↔ DNIT SNV; Ferrovias
Concedidas Infra ↔ Declaração de Rede ANTT 2024; Hidrovias Infra ↔ DNIT/ANTAQ;
Instalações Portuárias Infra ↔ ANTAQ; Eclusas Infra ↔ fontes textuais
ANTAQ/DNIT. O item ANTT `Trecho Concedido` e a camada linear Infra são
produtos distintos (tabela de concessões versus segmentos com geometria),
mas não existe chave comum confirmada. Os valores de contagem diferentes
indicam recortes/versões distintos, não erro automaticamente.

## 7. Lacunas logísticas e sequência recomendada

1. **Fixar versões e proveniência:** registrar URL, data de publicação,
   referência, edição e hash; obter do DNIT/ANTT/ANTAQ dicionários e termos
   específicos de uso. Resolver o acesso oficial ao arquivo ferroviário sem
   contornar o 403.
2. **Harmonizar identificadores sem inferência:** documentar IDs SNV,
   segmentos ferroviários, pátios, instalações portuárias e campos BR/UF/km.
   Solicitar aos produtores uma chave/crosswalk oficial entre geometria
   ferroviária e Declaração de Rede; não unir por proximidade ou semelhança de
   nomes.
3. **Revisar conteúdo espacial:** testar CRS, geometrias inválidas,
   duplicatas, cobertura e coordenadas fora de área com critérios definidos;
   esclarecer os 60 pontos ANTAQ fora da envolvente aproximada e diferenças
   entre espelhos e fonte primária.
4. **Solicitar atributos operacionais:** operadores rodoviários: restrições
   de peso/dimensões, pontes, tráfego de perigosos, pedágios e interdições;
   ferroviários: tráfego vigente, capacidade instalada/vinculada/ociosa,
   carga por eixo e acesso a terminais; hidroviários: calado, profundidade,
   sazonalidade, eclusas e avisos de navegação; portuários: berços,
   armazenamento, movimentação/capacidade de granéis líquidos, restrições e
   ligações aos demais modais.
5. **Só então construir redes:** validar topologia e conexões por IDs ou
   evidência operacional, representar transferências como relações
   documentadas e preservar incerteza. Geometria próxima não constitui
   conexão.
6. **Separar avaliação técnica de compatibilidade de CO₂:** pressão, fluido,
   contaminantes, integridade, capacidade e requisitos regulatórios dependem
   de dados e estudos específicos; nenhum atributo público consultado basta
   para declarar aptidão.

O catálogo foi atualizado para registrar fontes primárias e espelhos com
papéis e maturidades separados. O registro de lacunas está em
[`attribute-gap-matrix.md`](./attribute-gap-matrix.md); o inventário resumido
está em [`source-register.md`](./source-register.md).
