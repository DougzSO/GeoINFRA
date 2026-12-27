# ADR-0031 — Modelar: visão `dynamic` (parâmetros → Calcular → mapa, tabela e gráfico)

Data: 15/12/2026. Situação: **ACCEPTED** (verificação em navegador registrada abaixo; sem validação
de engenharia). Usa o motor do [ADR-0029](ADR-0029-motor-no-navegador-pyodide.md) e a política do
[ADR-0030](ADR-0030-es-no-portal-como-demonstracao.md).

Aceito pelo responsável em 27/12/2026; a conferência visual será feita ao final.

## Decisão

1. **Nova visão `dynamic`** em `pilots.json`, com template próprio `data-view="dynamic"` (sem `id`
   nem `data-layer` do template de corredores; um teste confere). O SP passa para `dynamic`; o ES
   continua em `corridors`, byte a byte (um teste fixa o hash da entrada do registro, dos três
   templates do ES e de `modelar.js`).
2. **O painel é montado do contrato do piloto** (`engine/pilots/<id>.json`, compilado do
   `pilot.yaml`) **e de `cost-parameters.json`** (copiado para `engine/` pelo build do motor, com o
   hash no `engine.json`; um teste confere que é o arquivo-fonte). Cada campo mostra unidade, classe
   e selo de origem; editar um campo passa a origem para **USUÁRIO**.
3. **Classes de controle.** *Instantâneo*: só reexibe o último resultado (ordenação, métrica de cor
   do mapa, linhas do nível 2). *Rápido*: opção do motor (`supply_case`, `variant`, `k`, moeda,
   ano, `cost_overrides` etc.). *Preset*: grafo espacial e configurações de rede. Rápido e preset
   esmaecem mapa e tabela com “parâmetros alterados, resultado desatualizado” até **Calcular**.
4. **Padrão ao carregar ou F5**: grafo-base do piloto, configuração `a` (rotas independentes) e
   nenhuma opção alterada. A configuração `b` (rede compartilhada) é opcional e lenta (ADR-0029).
   Baixo e alto são opções de cenário (`supply_case`, `variant`), não colunas.
5. **Resultado.** Tabela nível 1 expansível em nível 2; selos de origem; avisos “não incluído” e
   “fora do domínio” sempre visíveis; barras empilhadas de CAPEX anualizado e OPEX ordenadas pelo
   objetivo; mapa colorido por custo **somente entre alternativas comparáveis** (mesma moeda e
   ano-base, mesmo volume entregue e regra de entrega, todas ótimas); caso contrário, uma cor por
   alternativa e aviso.
6. **CAPEX e OPEX não são saídas do motor.** São derivados do objetivo com `PIPE-CRF` e `PIPE-OM`
   efetivos (custo = capital × (CRF + O&M)); fretes de caminhão e ferrovia entram como OPEX. A
   página diz isso.
7. **Armazenamento**: banco IndexedDB próprio `geoinfra-modelar` (versão 1, store `runs`). O banco
   `geoinfra-workspace` do construtor de cenários não é aberto (teste). Salvar, duplicar, comparar
   (sem diferença entre moedas ou anos-base distintos), exportar CSV e JSON com parâmetros e selo.
8. **Correção do worker.** O Pyodide 314 recusa *classic workers* (“Classic web workers are not
   supported”). O worker do ADR-0029 usava `importScripts` e nunca tinha sido executado num
   navegador. Passa a ser *module worker* (`new Worker(url, {type: "module"})`,
   `import(pyodide.mjs)`). O paridade em Node não muda.

## O que sai

O inventário do SP (`modelar-inventory.js`, filtros de distância) deixa de ser exibido; o arquivo
e os dados em `pilot-sp-0/` permanecem (os testes de unidade o usam). Textos do SP em
`pilots.json` e no shortcode foram ajustados para não afirmar que “nada é calculado”.

## Limites

Alternativas de triagem exploratória, linhas retas esquemáticas, custo parcial (itens “não
incluído” ficam fora do total). Não é rota aprovada, viabilidade nem validação de engenharia.
Valores sem origem rastreável não são estimados.

## Reversão

`view: "inventory"` e `modules` anteriores no `pilots.json` para o SP. A correção do worker deve ser
mantida (sem ela o motor não inicia no Pyodide 314).
