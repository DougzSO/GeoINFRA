# ADR-0013 — `S_perm` é cenário permissivo de diagnóstico

Data: 14/12/2026. Estado: **ACCEPTED** (decisão do responsável pelo projeto).

## Contexto

O inventário do projeto classifica sítios arqueológicos cadastrados e cavidades
naturais como `fixo_protegido`. O cenário `S_perm` bloqueia só o grupo A e troca o
bloqueio do grupo B, onde estão essas ocorrências, por penalidade 30. O algoritmo
pode, portanto, atravessá-las se o desvio custar mais. A classificação do dado e o
tratamento no cálculo precisam ficar separados e explícitos.

Situação medida em 14/12/2026, com os pesos da 8E: nos seis pares, a 250 e 500 m,
os traçados de `S_perm` coincidem com os de `S_ref`; a 250 m, nenhum deles passa
por célula de sítio arqueológico ou de caverna. Isso descreve estes pesos e pares,
não garante o mesmo com outros.

## Decisão

`S_perm` é preservado **somente como cenário permissivo de diagnóstico e
sensibilidade**. Não é referência operacional, alternativa recomendada, evidência
de conformidade nem base para implantação.

### Regras de tratamento

| Caso | Tratamento |
|---|---|
| A. Geometria de proteção e fundamento confirmados, com vedação a intervir ou cruzar sustentada em documento | restrição rígida |
| B. Sítio arqueológico com localização ou área conhecida | preservar a geometria da fonte; nenhum cenário não diagnóstico o trata como custo adicional |
| C. Caverna com localização conhecida e sem zona de influência comprovada | não criar buffer genérico; registrar condicionante e necessidade de investigação; não declarar o corredor livre de restrições |
| D. Classificação de proteção sem extensão espacial ou fundamento suficiente | manter classificação e incerteza; sem zona de exclusão arbitrária e sem declarar conformidade ou viabilidade |
| E. Distâncias, zonas de influência e condicionantes legais | só parâmetros com fonte, fundamento e aplicabilidade documentados; distinguir restrição legal, condicionante, fator de resistência e gatilho de investigação |

### Como isso se aplica hoje

- Nos outros dez cenários, as células de sítios (área: centros e borda; ponto: a
  célula) e de cavernas (a célula do ponto) são intransponíveis. A célula de 250 m
  é **representação em grade**, não zona de proteção nem área de influência.
- Desviar da célula **não demonstra** que o traçado esteja fora da área de
  influência de uma cavidade nem da extensão de um sítio registrado como ponto.
  Todo corredor segue dependendo de investigação arqueológica e espeleológica.
- A área de influência de cavidade e a proximidade de sítio não têm peso
  (matriz 0.2, itens `sup_caverna_influencia` e `sup_sitio_proximidade`).
- O bloqueio de outras classes do grupo B não muda com este ADR e, em parte, é
  escolha de triagem (por exemplo, RPPN).

### Registro no esquema

- `parameter-registry.json`, bloco `scenario_policies`: `diagnostic_only`,
  finalidade de sensibilidade e negações de referência, recomendação, implantação
  e conformidade.
- A validação recusa qualquer outro cenário, inclusive derivado de `S_perm`, que
  desbloqueie elemento protegido.
- O comando de execução (P1) só roda `S_perm` com `--diagnostic` e grava o aviso no
  registro da execução.

## Fundamentos usados e o que falta verificar

- Lei 3.924/1961, arts. 2, 3 e 5 (proteção e vedação de destruição); Lei
  15.190/2025, arts. 43, II e 44, II, conforme a matriz 0.2.
- Decreto 10.935/2022 e cautelar na ADPF 935, conforme o
  [relatório 8E-2](../research/pilot-es-lote8e2.md).
- **Pendente:** conferência jurídica da ADPF 935 (mérito) e da Lei 15.190; alcance
  da vedação sobre travessia por duto, inclusive método não destrutivo; área de
  influência de cavidades. Este ADR não é parecer jurídico.

## Consequências

- Resultados históricos de `S_perm` são mantidos, sem recálculo.
- A aba Modelar passa a chamá-lo de "Diagnóstico permissivo (não é alternativa)" e
  mostra o aviso no detalhe do corredor (14/12/2026, `meta.json` da versão com APP;
  a referência 8E não muda). Continua selecionável. **Vale no portal público só
  depois de nova publicação.**
