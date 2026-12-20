# ADR-0040 — Origem-destino livre, fase 2: view `od` no Modelar

Data: 20/12/2026. Situação: **ACCEPTED** para a estrutura (1 a 4); os resultados são **triagem, não validados**.
Depende de [ADR-0038](ADR-0038-escopo-por-modal-e-liquefacao.md) e [ADR-0039](ADR-0039-od-livre-fase-1.md).

## Decisão

O Modelar ganha a aba **Origem e destino livres** (view `od`, em SP e ES). O usuário clica origem e destino
(ou digita lon/lat, EPSG:4674), informa a vazão em kt/a (**obrigatória, sem valor padrão**) e recebe, por
combinação, a alternativa de menor LCOT. Todo custo sai do motor `geoinfra.costs` em Pyodide; o JavaScript
só busca rotas e distâncias.

1. **Combinações**: duto; caminhão; caminhão + ferrovia + caminhão; caminhão + navio + caminhão;
   duto + navio + caminhão. Combinação impossível vira motivo explícito (ex.: nenhum porto marítimo a menos
   da distância máxima do destino).
2. **Duto**: menor custo na grade 1 km, só na janela (caixa de origem e destino + margem) e só com os blocos
   necessários. Caminhão: grafo rodoviário IBGE BC250. Ferrovia: malha IBGE BC250 (a malha ANTT não é
   roteável). Navio: distância na rede marítima de 5 km, **sem calado, sem rota real**. Hidrovia VEN não é
   usada.
3. **Terminal/porto "próximo"** é filtro em linha reta, não prova de conexão nem de manuseio de CO₂. O trecho
   de acesso fora da rede é declarado e cobrado como caminhão.
4. **Seleção de candidatas**: ordena por heurística (taxas do JSON; duto = 0,25 × taxa do caminhão, **só para
   ordenar**) e escolhe, entre até 3 candidatas por combinação, a de menor LCOT precificado pelo motor.

## Custo do navio (modo `ship`)

Fonte: ZEP (2011), Tabela 1 — 2,5 Mt/ano, Europa, EUR/t de 2009, **sem liquefação**: 180/500/750/1500 km =
8,2/9,5/10,6/14,5. Interpolação linear; fora de 180–1500 km extrapola o segmento extremo e marca "fora do
domínio". Vazão fora de 2,5–20 Mt/ano é só sinalizada, nunca reescalada. O contexto é europeu; **não foi
calibrado para o Brasil**. Liquefação (LIQ-ZEP) entra uma vez por cadeia com trecho não-duto; transbordo
(TRANSFER-HANDLING, 2,0 USD/t, Stolaroff 2021, só carregamento) entra a cada troca de modal. Itens não
incluídos: condicionamento, carga/descarga em porto, taxas e terminais portuários.

## Parâmetros HIPÓTESE (editáveis na interface)

Margem da janela 100 km; distância máxima a terminal/porto 100 km; acesso máximo 50 km; até 5 candidatas por
combinação (3 mantidas). Superfície W1 (ADR-0039).

## Limitações conhecidas

- `terminals.json.gz` publicado contém `NaN` (JSON inválido). O cliente tolera (vira nulo). Regenerar com
  `allow_nan=False` exige autorização (escreve dados).
- O gráfico 2 é LCOT × vazão (5 vazões), não a curva por planta das views dos pilotos.
- Preço de caminhão/ferrovia segue as tarifas do JSON, com os escopos do ADR-0038.
- Tempo de rota medido no navegador: cerca de 170–520 ms por par (3 pares de fumaça); o primeiro cálculo
  inclui a carga do Pyodide.

## Validação

`tests/js/od.test.cjs` (janela, acesso, combinações), `tests/test_od_pricing.py` (modo `ship`, itens de
cadeia, selos e paridade Pyodide × Python, tolerância 1e-9), `tests/smoke/test_od_smoke.py` (dois cliques e
Calcular em três pares: dentro de SP, SP–ES, litoral–interior). Validação estrutural; não é validação de
engenharia.
