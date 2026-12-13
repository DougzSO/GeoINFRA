# Lote 8B — conectividade, emissões, restrições e corredores hipotéticos (ES)

> Os resultados dos corredores foram revistos no [Lote 8C](pilot-es-lote8c.md);
> os originais estão em `data/networks/pilot_es_hypothetical/baseline_8B/`.

Data: 2026-12-13. Continua o [relatório do Lote 8A](pilot-es-network.md). Dados
do IPR/PUCRS: PUCRS. Instituto do Petróleo e dos Recursos Naturais. Plataforma
GIS CCUS Brasil. Porto Alegre: IPR, 2024.

## 1. Conectividade documentada

Tabela completa: [connectivity_evidence.csv](../../data/networks/pilot_es/connectivity_evidence.csv);
documentos com SHA-256: [documents_manifest.csv](../../data/networks/pilot_es/documents_manifest.csv).

| Resultado | Itens |
|---|---|
| `CONFIRMED` | As três grafias de Cacimbas são a UTGC; a UTGC é interface de processamento, não duto contínuo; o gasoduto de transporte UTG Cacimbas–TIMS–Vitória (Autorização SIM-ANP 65/2022); quatro ramais derivam em linhas nomeadas na designação da ANP; as grafias da ECT de Lagoa Suruaca |
| `CONTRADICTED` | Os ramais com destino Fazenda Cedro e Lagoa Suruaca não terminam fisicamente nessas estações; "EXISTENTE" não significa em operação em Fazenda Cedro, Lagoa Suruaca e Lagoa Parda |
| `UNRESOLVED` | Grafias de Lagoa Parda; SDV-02; derivação Anchieta/GASCAV; conexão de qualquer emissor ou campo para CO₂ |

As confirmações de derivação combinam designação oficial e geometria e têm força
menor que um documento de interligação. As arestas do Lote 8A não foram
alteradas. A tabela da ANP e o IPR parecem ter origem comum, portanto não são
confirmações independentes entre si.

Consulta recusada e não contornada: relatório de fluxo da TAG (403), atos da ANP
(403), Autorização 924 no Diário Oficial (conexão encerrada), metodologia do IPR
(403), página da ESGás (403). ANTT e EPE não trouxeram evidência adicional sobre
as ligações investigadas; a EPE indica rotas planejadas no norte do estado, que
não são infraestrutura existente.

Intenções publicadas, sem valor de conectividade: memorando Petrobras–
ArcelorMittal (02/2024) para estudar um hub de CCS no estado.

## 2. Emissões

Tabela: [emissions_issues.csv](../../data/networks/pilot_es/emissions_issues.csv).
Nenhum valor foi substituído.

- ArcelorMittal (5,3 kt): incompatível com o escopo 1 do próprio registro
  (14.752 kt CO₂e) e com a estimativa do Climate TRACE (10.281 kt CO₂, 2023).
- Suzano (zero): o mesmo registro declara escopo 1 de 374 kt CO₂e.
- Lasa e Alcon: a cogeração aparece nas camadas 4 e 5; não somar as duas. A soma
  ES × PR publicada não inclui a biomassa da camada 5.
- Ano-base: ausente em todas as camadas.
- Cimenteiras atribuídas ao Climate TRACE: não reproduzidas na versão atual.

A coluna `co2_status` de `assets.csv` agora distingue `reported_value`,
`inconsistent_with_record`, `biogenic_only`, `zero_contradicted`,
`zero_unverified` e `not_reported`. A fonte não permite confirmar zero
verdadeiro. A marcação de inconsistência usa o limiar de triagem de 1% do escopo
1 do próprio registro.

## 3. Restrições territoriais e ambientais

Inventário com instituição, serviço, data de referência, escala, licença e
limitações: [layers_inventory.csv](../../data/networks/pilot_es_hypothetical/baseline_8B/layers_inventory.csv).
Classes e tratamento: [ADR-0006](../decisions/ADR-0006-hypothetical-corridors.md).
Área por classe: [constraint_classes.csv](../../data/networks/pilot_es_hypothetical/baseline_8B/constraint_classes.csv).
Os arquivos brutos ficam em `data/raw/lote8b/`, fora do Git.

## 4. Corredores HYPOTHETICAL

**Nenhum destes traçados está construído, autorizado ou em operação.** São
alternativas de triagem, sem custo, capacidade ou viabilidade.

Origens: ArcelorMittal Tubarão, Suzano Aracruz e a cimenteira João Santos
(Cachoeiro). Destinos: o campo terrestre candidato de menor custo (entre os 40
da bacia) e a UTGC, como porta de entrada hipotética. A fonte não informa
quantidade de CO₂ por campo, portanto a escolha do destino não considera
capacidade. O campo encontrado em todos os casos foi Lagoa Parda, por
proximidade em custo, não por aptidão.

Comprimento em km, cenário base (intervalo entre os quatro cenários):

| Origem | Lagoa Parda | UTGC |
|---|---:|---:|
| Tubarão | 107 (88–111) | 128 (107–138) |
| Aracruz | 45 (38–47) | 65 (57–75) |
| Cachoeiro | 254 (191–259) | 274 (210–286) |

Arquivos: [corridors.csv](../../data/networks/pilot_es_hypothetical/baseline_8B/corridors.csv)
(quilômetros em cada classe e parcela comum com o cenário base),
[corridors.geojson](../../data/networks/pilot_es_hypothetical/baseline_8B/corridors.geojson)
e [parameters.json](../../data/networks/pilot_es_hypothetical/baseline_8B/parameters.json).

Não gerados: trechos marítimos até campos ou aquíferos no mar, onde estão
candidatos relevantes, por falta de camadas marinhas.

## 5. Reprodução

```powershell
.\.venv\Scripts\python.exe scripts\build_pilot_network.py
.\.venv\Scripts\python.exe scripts\build_hypothetical_corridors.py
```

Os dois scripts leem apenas arquivos locais em `data/raw/`; os downloads não são
automatizados.

## 6. Limitações principais

- Pesos e exclusões são hipóteses sem calibração.
- Vegetação nativa, APP, fundiário, mineração, cavernas, assentamentos,
  geotecnia e zonas de amortecimento não entram no custo.
- Terras indígenas e quilombolas são o retrato de 2022 do IBGE.
- Elevação inclui copa e edificações.
- Geometrias de dutos usadas na preferência de faixa vêm do IPR, sem validação.
