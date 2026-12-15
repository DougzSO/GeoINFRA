# ADR-0014 — Arquitetura multipiloto

**Status:** ACCEPTED. **Data:** 14/12/2026. Aceito pelo responsável após a
revisão visual da primeira implementação.

## Contexto

São Paulo passa a ser o primeiro estudo aplicado e o Espírito Santo o segundo. A
aba Modelar estava presa ao ES. O ADR-0012 (portal estático, cálculo local, motor
único) permanece.

## Decisão

1. Um registro central, `site/static/data/modelar/pilots.json`, lido pela página
   e por `src/geoinfra/pilots.py`. Cada piloto aponta suas pastas, configuração,
   módulos, execuções publicáveis, limitações e versão de dados. Parâmetros
   continuam definidos só no registro P0.
2. Os dados do ES não se movem. Dados de um piloto não podem compartilhar pasta
   com outro.
3. A página tem um seletor e **visões** por tipo (`corridors`, `inventory`). Cada
   troca destrói a visão anterior e monta outra; o estado é guardado por piloto.
4. Carregamento sob demanda, com cache por `pilot_id`, versão e arquivo; resposta
   de seleção anterior é descartada.
5. Piloto sem dados aparece como “em preparação”; nunca há recurso silencioso a
   outro piloto.
6. No P1, `run.json` e `snapshot.json` passam a registrar `pilot_id` e a versão
   de dados. O fingerprint não muda. Execuções anteriores, sem o campo, são do ES.
7. Links antigos (com filtros do ES e sem `pilot`) abrem o ES; sem parâmetros,
   abre SP.

## Consequências e limites

- Um piloto novo com a visão `inventory` precisa só de entrada no registro e de um
  conjunto de dados; texto próprio é opcional.
- A visão `corridors` ainda pressupõe o formato 8E; SP a usará quando tiver
  corredores no mesmo contrato.
- O motor de roteamento (`scripts/geoinfra_run.py`) só atende o ES; SP é recusado
  até ter insumos e cenários próprios.
- Os limiares de seleção de SP são filtros de exibição, não parâmetros do
  registro. Passam ao P0 quando alimentarem cálculo.
- A troca de piloto nunca recalcula.

## Adendo (15/12/2026): área explicativa comum

Cada piloto traz no registro (`pilots.json`, campo `explainer`) o mesmo conjunto de sete
seções: identificação, o que está implementado, limitações, parâmetros ajustáveis,
parâmetros protegidos ou derivados, status metodológico e próximos passos. O componente
`modelar-shell.js` as exibe no cabeçalho do piloto, acima do mapa; o texto é de cada piloto e
`validate_registry` recusa seção vazia. A área fica dentro do cabeçalho do piloto, sem bloco separado. Os "parâmetros ajustáveis" listam só os controles
que existem na página (filtros e camadas); pesos, grade, fatores de captura e fator
sazonal são protegidos e aparecem em seção própria. Nenhum cálculo foi alterado.
