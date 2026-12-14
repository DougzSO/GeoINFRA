# VMBE — fundamentação dos critérios de roteamento

Versão 0.2, 14/12/2026 (Lote 8E-2). Aceita pelo
[ADR-0011](../decisions/ADR-0011-vmbe.md). Aplicação e resultados em
[`pilot-es-lote8e2.md`](../research/pilot-es-lote8e2.md); a proposta 0.1 está em
[`pilot-es-lote8e.md`](../research/pilot-es-lote8e.md). Aplica-se ao piloto do
Espírito Santo, porção terrestre. Modal dos corredores: indefinido, salvo no
cenário `S_duto`.

**O que a VMBE é:** uma metodologia própria, transparente e reproduzível para
dizer de onde vem cada critério de roteamento, o que ele pode fazer no modelo e
quanto o resultado depende dos pesos.

**O que ela não é:** calibração, validação externa, projeto de engenharia,
parecer jurídico nem licenciamento. Nenhum peso foi calibrado.

## Arquivos

| Arquivo | Conteúdo |
|---|---|
| [`vmbe-criteria-matrix.csv`](../../data/assumptions/vmbe-criteria-matrix.csv) | 49 linhas: 34 classes e 2 fatores de co-localização da versão 8E, mais 13 suplementares fora da superfície |
| [`vmbe-evidence-register.csv`](../../data/assumptions/vmbe-evidence-register.csv) | Situação de fundamentação e do peso de cada um dos 36 itens, presa ao hash de `v8E/parameters.json` |
| [`vmbe-sources.csv`](../../data/assumptions/vmbe-sources.csv) | Fontes citadas, URL, data, cobertura da leitura e hash |
| [`vmbe-v0.1/`](../../data/assumptions/vmbe-v0.1/) | Cópia da matriz aprovada, com 35 itens |
| [`v8E/parameters.json`](../../data/networks/pilot_es_hypothetical/v8E/parameters.json) | Classes, pesos e cenários vigentes |

## Domínios e classes

Os três domínios (ambiental, socioterritorial, engenharia de traçado) são áreas
de fundamentação, não pessoas.

| Classe | Significado | Efeito permitido no modelo |
|---|---|---|
| 1 | Exclusão obrigatória com fundamento demonstrado | Bloqueio |
| 2 | Gatilho de consulta, manifestação ou autorização | Aviso; não exclui por si |
| 3 | Condicionante que pode exigir mitigação ou solução específica | Penalidade alta ou bloqueio declarado como escolha de triagem |
| 4 | Penalização espacial na superfície de resistência | Penalidade |
| 5 | Preferência de traçado justificada | Fator redutor |
| 6 | Lacuna ou incerteza | Aviso; penalidade só se testada também em zero |

Proximidade não vira proibição. Os bloqueios atuais dos grupos A e B continuam,
mas só `uc_exclusao` (parque, reserva biológica e estação ecológica) está na
classe 1. A RPPN tem classe própria, no grupo B. Os demais bloqueios são escolhas de triagem, mais
restritivas do que o texto legal lido.

## Cadeia de evidência

Cada critério separa quatro afirmações:

1. **Por que o critério existe:** obrigação legal, recomendação normativa,
   evidência de literatura ou hipótese de modelagem.
2. **Como é medido:** camada, data, regra espacial e limitação.
3. **O que faz:** bloqueio, penalidade, fator ou aviso.
4. **Quanto pesa:** sempre `hipótese não calibrada`.

Situação da fundamentação (vale para o critério, nunca para o peso):

| Situação | Regra |
|---|---|
| fundamentado | Há dispositivo ou fonte lida que sustenta a relevância do critério |
| parcial | A fonte sustenta por analogia, em parte, ou só por literatura |
| hipótese | Só julgamento do projeto |
| lacuna | Falta dado, camada ou texto da norma |

Uma fonte que não pôde ser lida não fundamenta nada.

## Normalização e função de custo

Cada classe é uma máscara binária por célula de 250 m. Não há normalização de
valores contínuos. O custo da célula é:

```text
custo = (1 + Σ penalidade × máscara) × fator de co-localização
```

O menor fator de co-localização prevalece. Células bloqueadas têm custo
infinito.

**Travessias** não entram na soma por célula. Cada passo entre centros de células
vizinhas que corta uma drenagem é um evento, da maior classe cortada, com custo
`peso × (250 / célula em m) × fator médio das duas células`. Largura, margens e
método construtivo não estão nos dados.

Consequências:

- os pesos não são normalizados nem hierárquicos, então não há totais de grupo a
  preservar;
- o índice de custo de cenários com pesos diferentes não é comparável;
- um rio sinuoso pode gerar mais de um evento, e a contagem ainda depende um
  pouco da malha;
- o fator de co-localização também reduz as penalidades.

## Justificativa dos pesos

A literatura lida apoia a **seleção** de camadas e o uso de superfícies de custo
multicritério. Nenhum estudo fornece pesos transferíveis ao Espírito Santo. Os
fatores de Lütz et al. (2026) aparecem na matriz só como comparação: a fórmula e
as variáveis são outras.

Por isso a VMBE **não cria novos valores numéricos**. Os atuais seguem como
valores centrais de teste. A robustez é avaliada variando-os, não defendendo-os.
AHP não foi usado: não há julgamentos par a par para alimentar o método.

## Cenários

Pesos anteriores preservados em `parameters.json` como referência histórica.

| Cenário | Definição | Pergunta |
|---|---|---|
| `S_ref` | Pesos anteriores, com RPPN separada, travessias por evento e planície sem a marinha arenosa | Referência |
| `S_soc` | assentamento e áreas urbanas ×3 | Prioridade socioterritorial |
| `S_eng` | declividades, relevo, afloramento, risco e travessias ×3 | Prioridade de engenharia |
| `S_amb` | pesos do `S_amb` histórico | Prioridade ambiental |
| `S_igual` | todas as penalidades = 4 (mediana) | O resultado depende da diferenciação? |
| `S_sem_desconhecido` | `uso_desconhecido` = 0 | Só teste |
| `S_rppn` | RPPN penalizada (30) em vez de bloqueada | Efeito de separar a RPPN |
| `S_duto` | entorno de 5 km de TI e quilombo titulado penalizado (30) | Implantação de duto |
| `S_coloc` | fatores 0,7 e 0,85 para faixas existentes | Co-localização |
| `S_perm` | grupo B vira penalidade 30 | Exclusão contra penalidade |
| `S_dist` | sem penalidades | Só bloqueios |

A variante de 3 km (Portaria 60/2015) é apenas comparativa e não foi executada.

## Sensibilidade e robustez

| Teste | Método | Situação na 8E |
|---|---|---|
| Peso individual | cada peso contínuo a 0,5× e 2× | executado a 250 m |
| Pesos conjuntos | log-uniforme em [0,5; 2], semente 20261214, ordem das famílias preservada | 200 rodadas a 250 e a 500 m |
| Resolução | 500 m contra 250 m | executado |
| Planície | atual, zero, só várzea, só flúvio-marinha | executado |
| Exclusão contra penalidade | grupo B e RPPN | executado; grupo A não testado |
| Dados ausentes | retirar uma camada por vez | só `uso_desconhecido` |
| Pontos extremos | deslocar origens e destinos | não executado |

A faixa 0,5–2 é hipótese de teste, não intervalo de confiança. Parâmetros legais e
categóricos não variam.

**Métricas contínuas:** comprimento, fração do novo traçado a até 1 km do
`S_ref`, fração do `S_ref` preservada, percentis e frequência de uso das células.

**Indicador de alta estabilidade (operacional, não é padrão científico):** pelo
menos 90% das rodadas do teste conjunto com 90% de sobreposição nos dois
sentidos. Também se reportam 80% e 95%.

## Comparação com infraestrutura real

Dutos existentes são evidência do que já foi construído, nunca prova de
conformidade ou de aptidão para CO₂. Muitos podem ser anteriores às restrições
atuais (datas não conferidas). A matriz traz, por critério, os valores por 100 km
de gasodutos de transporte, gasodutos de escoamento, oleodutos e dos corredores
de referência.

## Liberação de custos exploratórios

Ver o item 5 do [ADR-0009](../decisions/ADR-0009-ttea-basis-and-boundary.md).

## Regra de atualização

Mudou `v8E/parameters.json`, o hash do registro deixa de valer e
`tests/test_vmbe.py` falha até o registro ser refeito e revisto.
