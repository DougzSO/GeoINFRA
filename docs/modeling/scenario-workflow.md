# Fluxo de definição e avaliação de cenários

## Estados

- `draft`: rascunho incompleto permitido; pode conter valores nulos.
- `ready_for_evaluation`: exige dados mínimos e evidências; não significa que o cenário seja fisicamente viável.
- `archived`: cenário preservado, mas fora do conjunto ativo.

## Entradas esperadas

1. Identificação e área de estudo.
2. Origem e destino, vinculáveis a nós quando a rede estiver validada.
3. Composição, base de composição e fase da corrente.
4. Vazão e unidade, com período/perfil quando definido.
5. Modais candidatos.
6. Restrições técnicas, operacionais, geográficas e regulatórias.
7. Premissas e registros de evidência.

## Gates antes de avaliação

- Composição definida e referenciada.
- Fase e intervalo operacional documentados.
- Vazão, unidade e horizonte definidos.
- Origem/destino identificáveis.
- Modalidades selecionadas.
- Restrições e premissas registradas.
- Evidência rastreável para os parâmetros usados.

A validação do YAML verifica estrutura e consistência básica. Não verifica termodinâmica, integridade de dutos, segurança, licenciamento, disponibilidade de capacidade, roteamento GIS ou custos.

## Ferramentas

O portal inclui um construtor estático para exportar rascunhos JSON. A validação local é feita por:

```powershell
python -m geoinfra.scenario_cli data/scenarios/templates/scenario-template.yaml
```
