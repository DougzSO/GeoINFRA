# Referências do Lote 8E (VMBE)

Fontes consultadas em **2026-12-14** para fundamentar os critérios de roteamento de dutos de CO₂.

- Os arquivos ficam em `arquivos/`, **fora do Git** (documentos de terceiros). Os hashes estão em `SHA256SUMS.txt`.
- As páginas HTML são cópias do que o site entregou na data da consulta. O texto dos PDFs foi extraído com `pdftotext`; figuras e algumas tabelas podem não ter sido capturadas.
- Nada aqui é validação de engenharia, parecer jurídico ou licenciamento. Vigência, alterações posteriores e ações judiciais **não foram verificadas**.

**Leitura:** `lido` = trecho citado conferido no texto; `parcial` = só parte do documento; `não usado` = salvo, mas não fundamenta nada.

## Legislação (`arquivos/01-legislacao/`)

| Arquivo | Fonte | Leitura | Achado | Uso no GeoINFRA |
|---|---|---|---|---|
| `conama-001-1986_avaliacao-impacto` (.html, .pdf) | CONAMA. [HTML, cópia não oficial](https://www.normasbrasil.com.br/norma/resolucao-1-1986_94898.html); [PDF, IEMA-ES](https://iema.es.gov.br/Media/iema/CQAI/FIGURAS/CRSS/CONAMA/CONAMA_001_1986.pdf) | lido | Art. 2º, V lista "Oleodutos, gasodutos, minerodutos…"; art. 5º, I exige contemplar "todas as alternativas tecnológicas e de localização"; art. 6º inclui sítios arqueológicos e culturais | Obrigação legal de comparar corredores alternativos. Aplicar a duto de CO₂ é interpretação (a norma não cita CO₂) |
| `decreto-13095-2026_ccs` (.html, .pdf) | [Senado](https://legis.senado.leg.br/norma/43676728/publicacao/43678850); [PDF, MME](https://www.gov.br/mme/pt-br/acesso-a-informacao/legislacao/decretos/2026/decreto-n-13-095-2026.pdf) | lido | Art. 2º, VI: priorizar o reaproveitamento de gasodutos, quando viável; art. 7º: autorização da ANP, que não dispensa licenciamento | Gatilho de autorização; preferência por infraestrutura existente. Não foram achadas distâncias de segurança nem regra de faixa |
| `lei-14993-2024_combustivel-do-futuro.html` | [Planalto](https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2024/lei/l14993.htm) | parcial (arts. 26–29) | Transporte de CO₂ por duto depende de autorização da ANP, que o regula (arts. 26 e 28) | Gatilho de autorização |
| `lei-15190-2025_licenciamento.html` | [Planalto](https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2025/lei/l15190.htm) | parcial (arts. 29, 43, 44 e Anexo) | Art. 29, I: alternativas locacionais no EIA, "quando couber". Anexo, dutos: **8 km (bioma Amazônia), 5 km (demais)**. Art. 43: a distância define quando ouvir autoridades sobre terras indígenas e quilombolas; bens culturais e unidades de conservação seguem interseção | Gatilho de consulta, não exclusão |
| `portaria-interministerial-60-2015` (.pdf, `_dou.pdf`, `_anexos-copia-nao-oficial.pdf`) | [IPHAN](https://www.gov.br/iphan/pt-br/patrimonio-cultural/licenciamento-ambiental/Portaria_Interministerial_60_de_24_de_marco_de_2015.pdf); [DOU, via Palmares](https://www.gov.br/palmares/pt-br/midias/arquivos-menu-departamentos/dpa/legislacao/portaria-interministerial-60-2015-dou.pdf); anexos: InfoAmazonia | lido (presunção e Anexo I) | "presume-se a intervenção" em terra indígena quando o empreendimento está nela ou pode causar impacto direto, respeitado o Anexo I. Anexo I, dutos: **5 km (Amazônia Legal), 3 km (demais)** | Gatilho de consulta no licenciamento federal. **Diverge da Lei 15.190** (ver abaixo) |
| `anp-resolucao-6-2011_dutos-terrestres.html` | ANP. [Cópia não oficial](https://www.normasbrasil.com.br/norma/resolucao-6-2011_115261.html) | lido | Institui o RTDT para oleodutos e gasodutos; não menciona CO₂ | Base do RTDT |
| `constituicao-federal-1988.html` | [CF, arts. 225 e 231; ADCT art. 68](https://www.planalto.gov.br/ccivil_03/constituicao/constituicao.htm) | parcial (artigos citados) | Art. 231 §2 (usufruto exclusivo) e §6 (nulidade de atos de ocupação, salvo interesse público da União em lei complementar); ADCT 68 (propriedade quilombola) | Restrição severa em terra indígena e território quilombola |
| `lei-9985-2000_unidades-de-conservacao.html` | [Lei 9.985/2000](https://www.planalto.gov.br/ccivil_03/leis/l9985.htm) | parcial (artigos citados) | Arts. 7, 8, 12–15, 21, 25 e 46: regimes das UC, zona de amortecimento e aprovação de infraestrutura | Critérios de unidades de conservação |
| `lei-12651-2012_codigo-florestal.html` | [Lei 12.651/2012](https://www.planalto.gov.br/ccivil_03/_ato2011-2014/2012/lei/l12651.htm) | parcial (artigos citados) | Art. 4 (APP: margens, >45°, restinga, mangue), art. 8 (intervenção por utilidade pública), art. 11 (25°–45°) | APP, mangue, restinga, travessias e declividade |
| `lei-11428-2006_mata-atlantica.html` | [Lei 11.428/2006](https://www.planalto.gov.br/ccivil_03/_ato2004-2006/2006/lei/l11428.htm) | parcial (artigos citados) | Arts. 14 e 20–22: supressão excepcional, sem alternativa técnica e locacional, com EIA | Vegetação nativa |
| `lei-3924-1961_sitios-arqueologicos.html` | [Lei 3.924/1961](https://www.planalto.gov.br/ccivil_03/leis/1950-1969/l3924.htm) | parcial (artigos citados) | Arts. 1, 3 e 5: proteção e vedação de destruição | Sítios arqueológicos |
| `decreto-lei-227-1967_codigo-de-mineracao.html` | [Decreto-Lei 227/1967](https://www.planalto.gov.br/ccivil_03/decreto-lei/del0227.htm) | parcial (artigos citados) | Art. 42 trata da recusa de lavra; não regula o cruzamento por duto | Títulos minerários (apoio parcial) |
| `decreto-4887-2003_quilombolas.html` | [Decreto 4.887/2003](https://www.planalto.gov.br/ccivil_03/decreto/2003/d4887.htm) | parcial (artigos citados) | Art. 2: definição e autoatribuição | Território quilombola |
| `decreto-10935-2022_cavidades-naturais.html` | [Decreto 10.935/2022](https://www.planalto.gov.br/ccivil_03/_ato2019-2022/2022/decreto/d10935.htm) | parcial (artigos citados) | Arts. 1, 4, 6 e 12: proteção de cavidades; **revoga o Decreto 99.556/1990**; trechos com remissão à ADPF 935 | Cavernas |

### Divergência de distâncias para dutos

| Norma | Recorte amazônico | Demais regiões (inclui o ES) |
|---|---|---|
| Portaria Interministerial 60/2015 | 5 km (Amazônia Legal) | 3 km |
| Lei 15.190/2025 | 8 km (bioma Amazônia) | 5 km |

A lei é posterior e hierarquicamente superior à portaria, o que sugere que seus valores prevalecem. Isso é **interpretação, pendente de confirmação jurídica**. Em nenhum caso a distância é zona de exclusão.

## Normas técnicas (`arquivos/02-normas-tecnicas/`)

| Arquivo | Fonte | Leitura | Achado | Uso no GeoINFRA |
|---|---|---|---|---|
| `anp-rtdt-2011_dutos-terrestres.pdf` | ANP, Regulamento Técnico nº 2/2011 | parcial (escopo, definições, trechos) | Requisitos de segurança **operacional** para oleodutos e gasodutos; define "Faixa de Dutos" sem fixar largura nos trechos lidos; não menciona CO₂ | Vocabulário (faixa, classe de locação). Não sustenta critério de traçado para CO₂ |
| `iso-27913-2024_previa.pdf` | ISO, prévia do iTeh | parcial (**prévia**: para na seção 5.2.2) | O sumário mostra seções sobre filosofia de segurança (6.2) e layout do duto (6.9), cujo texto não está na prévia | Recomendação normativa **inacessível**: nenhum parâmetro pode ser atribuído a ela |
| `phmsa-adb-2019-01_inundacao.pdf` | [PHMSA ADB-2019-01](https://www.govinfo.gov/content/pkg/FR-2019-04-11/pdf/2019-07132.pdf), 84 FR 14715 | integral | Inundação e erosão fluvial ameaçam dutos, sobretudo em travessias (EUA); sem peso nem critério de traçado; pode ter sido superado em 2022 (não obtido) | Analogia para o critério de planície de várzea |
| `dnv-rp-f104-2021.pdf` | DNV, edição 2021 | **não usado** | Cópia traz aviso de uso restrito a um assinante nomeado e proibição de redistribuição | Não usar nem compartilhar; obter por acesso licenciado |
| `dnv-rp-f104_pagina-de-apresentacao.html` | [DNV](https://www.dnv.com/energy/standards-guidelines/dnv-rp-f104-carbon-dioxide-pipeline-systems/) | parcial | Edição vigente na página: 2026, paga | Registro da existência e do escopo |

## Literatura (`arquivos/03-literatura/`)

| Arquivo | Referência | Leitura | Achado | Uso no GeoINFRA |
|---|---|---|---|---|
| `bagli-2011_roteamento-linhas-mce.pdf` | Bagli, Geneletti e Orsi (2011). *EIA Review* 31:234–239. [doi](https://doi.org/10.1016/j.eiar.2010.10.003) | parcial | Linha de 132 kV: pesos por especialistas, sensibilidade com 2000 sorteios (±25% nos escores); pequenas mudanças nos pontos de origem e destino mudam muito o traçado | Método LCP + multicritério; testar variação dos pontos extremos |
| `chen-2010_sensibilidade-de-pesos.pdf` | Chen, Yu e Khan (2010). *Environ. Model. Softw.* 25:1582–1591. [doi](https://doi.org/10.1016/j.envsoft.2010.06.001) | parcial | Varia um peso por vez (OAT) com AHP e mapeia onde o resultado muda | Primeiro teste de sensibilidade, simples e reproduzível |
| `ligmann-zielinska-2014_incerteza-de-pesos.pdf` | Ligmann-Zielinska e Jankowski (2014). *Environ. Model. Softw.* 57:235–247. [doi](https://doi.org/10.1016/j.envsoft.2014.03.007) | parcial | Monte Carlo sobre os pesos; mapas de média, desvio-padrão e sensibilidade | Separar corredores robustos dos que dependem dos pesos |
| `feizizadeh-2014_sensibilidade-de-pesos.html` | Feizizadeh, Jankowski e Blaschke (2014). *Computers & Geosciences* 64:81–95. [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC4375947/) | parcial | Monte Carlo e sensibilidade global; aponta limitações do AHP | Apoia o plano de sensibilidade (estudo de deslizamentos) |
| `malczewski-jankowski-2020_multicriterio-espacial.pdf` | Malczewski e Jankowski (2020). *IJGIS*. [doi](https://doi.org/10.1080/13658816.2020.1712403) | parcial | Métodos multicritério diferentes podem gerar resultados bem diferentes; a prática comum é variar um parâmetro por vez, de forma determinística | Justifica comparar cenários e não depender de um único método |
| `durmaz-2019_rota-de-duto-ahp.html` | Durmaz, Ünal e Aydın (2019). *ISPRS IJGI* 8(4):173. [doi](https://doi.org/10.3390/ijgi8040173) | parcial | Duto de gás: LCP com pesos AHP; MDE de 30 m e 100 m geram rotas e custos diferentes | Teste de sensibilidade à resolução |
| `lutz-2026_dutos-co2-alemanha.pdf` | Lütz et al. (2026). *Carbon Capture Sci. Technol.* 20:100667. [doi](https://doi.org/10.1016/j.ccst.2026.100667) | parcial | Rede de CO₂: células de ~1 km com fatores de custo (população, uso do solo, declividade, corredores existentes) | Seleção de camadas e preferência por corredores existentes |
| `schooley-2023_dados-rotas-co2.html` | Schooley et al. (2023). *Data in Brief* 52:109984. [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC10751843/) | parcial | 47 camadas para rotas de CO₂; pesos a partir de recomendações e regras de construção de dutos (EUA) | Referência de camadas. Valores dos EUA não se aplicam ao ES |
| `dnv-2011_sintese-da-rp-f104.pdf` | Artigo GHGT-10, *Energy Procedia* 4:3032–3039 (acesso aberto). [doi](https://doi.org/10.1016/j.egypro.2011.02.214) | parcial (resumo) | Resume a primeira versão da RP da DNV; **não é a norma** | Contexto histórico; não serve como fonte de parâmetros |

**Nenhum dos estudos fornece pesos transferíveis ao Espírito Santo.**

## Ainda falta

| Referência | Motivo | Link |
|---|---|---|
| ISO 27913:2024, texto integral | O arquivo salvo é só a prévia; norma paga | [ISO](https://www.iso.org/search.html?q=27913) |
| DNV-RP-F104, edição 2026, por acesso licenciado | Norma paga; verificar assinatura institucional | [DNV](https://www.dnv.com/energy/standards-guidelines/dnv-rp-f104-carbon-dioxide-pipeline-systems/) |
| IN IPHAN 01/2015 e IN FUNAI 02/2015 (regulamentação da Portaria 60) | Não obtidas | buscar em fonte oficial |
| Resoluções CONAMA 347/2004 e 428/2010 | Não relidas | buscar em fonte oficial |
| Situação da ADI 7913 e mérito da ADPF 935 | Site do STF respondeu HTTP 403. A cautelar referendada em 26/04/2024 foi lida só em resumos de terceiros ([Trilhante](https://informativos.trilhante.com.br/julgados/stf-adpf-935-mc-ref-df), [Migalhas](https://www.migalhas.com.br/quentes/406291)) | [STF](https://portal.stf.jus.br) |
| SGB, Geodiversidade do Espírito Santo (2014) | 123 MB, não baixado | [RIGeo](https://rigeo.sgb.gov.br/handle/doc/15426) |
| Aviso PHMSA de 2022 sobre inundação | HTTP 403 | [PHMSA](https://www.phmsa.dot.gov) |
