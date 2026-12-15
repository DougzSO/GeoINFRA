# ADR-0021 — Classes de localização e governança de parâmetros editáveis

Data: 15/12/2026. Situação: aceito pelo responsável do projeto (orientação de
15/12/2026). Não altera ADRs anteriores nem o registro de parâmetros.

## Contexto

A SP-2.5 / P3 procurou posições para os 11 produtores da ANP que têm oferta estimada
(classe C) mas não têm coordenadas. As fontes encontradas dão endereço rural de
cadastro, e uma fonte secundária deu pontos cujo vínculo com a instalação não pôde ser
confirmado. Era preciso fixar o que conta como localização, e registrar a orientação
sobre quais parâmetros o usuário poderá editar no futuro.

## Decisão

1. **Classes de localização.** A (confirmada: ponto ou geometria oficial identificando
   a unidade industrial sem ambiguidade); B (endereço oficial geocodificado com
   confirmação independente de que o ponto é o complexo industrial); C (fonte
   secundária ou evidência incompleta, só diagnóstico); D (não localizada). Só A e B
   são candidatas à integração espacial. A e B exigem confirmação independente
   registrada; sem ela o ponto cai para C.
2. **Não se aceita** como posição: centroide municipal, sede ou escritório da empresa,
   ponto arbitrário no município, posição inferida só pelo nome.
3. **Guarda contra duplicata.** Um ponto candidato a menos de uma célula (500 m) de uma
   unidade do inventário já localizada não é atribuído à instalação nova (classe D).
4. **A coordenada original nunca é deslocada.** A célula de 500 m vem de `Model.cell`;
   como ela faz snap silencioso, a distância do ponto ao centro da célula é registrada.
   A célula é representação computacional, não prova de conexão.
5. **Proximidade** às redes registradas: A e B, distância de integração potencial; C,
   diagnóstico indicativo com fonte e classe visíveis; D, nenhuma. Nenhuma aresta é
   criada; uma extensão futura será uma alternativa própria, com custo, restrições e
   parâmetros.
6. **Situação cadastral e operação** ficam em campos próprios, com data de referência,
   separados da oferta. Situação cadastral não prova operação; proprietário, operador e
   instalação física são distinguidos; nada transfere capacidade entre empresas sem
   evidência.
7. **Parâmetros editáveis futuros** (nada é implementado agora). Categorias: (a)
   observados ou fornecidos por fonte; (b) derivados; (c) de projeto; (d) hipóteses
   provisórias; (e) protegidos pelo método. Um parâmetro só vira controle editável se:
   tiver unidade e significado; houver faixa tecnicamente plausível; sua influência for
   explicada; o cálculo consumir o valor alterado; e o resultado registrar o snapshot
   usado. Sem valor brasileiro ou referência aplicável: propor valor-base plausível,
   justificado por literatura, norma, propriedade física ou engenharia; marcar como
   hipótese; propor limites baixo e alto de sensibilidade; registrar se exige validação
   externa. Não se inventam valores.
8. **Candidatos já identificáveis** (apenas registro para o desenho do motor e da
   interface): fração de captura (hipótese; 0,85 / 0,95 / 1,00 no SP-1c); fator de
   julho (hipótese; hoje uniforme); limites de capacidade do teste hipotético do
   SP-2.4 (hipótese); pesos dos snapshots P e W1 do SP-1b (hipóteses de método);
   coordenadas de instalações (observado, só classe A/B). Protegidos pelo método: grade
   de 500 m, ausência de conectividade por proximidade, regras de classe, guarda
   contra duplicata, um snapshot por grafo.

## Consequências

- Resultado da P3: 0 A, 0 B, 1 C, 10 D; os 11 seguem no balanço agregado.
- A tabela de proximidade só existe para classes A, B e C; os testes verificam isso.
- Qualquer posição verificada depois (com identificação de quem a verificou) entra como
  nova evidência e reclassifica sem reabrir resultados anteriores.
