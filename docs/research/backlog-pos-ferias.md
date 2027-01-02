# Próximos passos levantados em 26/12/2026

Não substitui o plano v3 (fora do repositório) nem o `STATUS.md`. Lista o que foi visto na conferência desta data.

## Pode ser feito sem decisão do responsável

| Item | Entrega | Observação |
|---|---|---|
| M7 no portal | **feito em 28/12/2026 (`01204ed`)** | aprovado visualmente pelo autor em 29/12/2026 |
| M7, faixas | fontes buscadas em 27/12/2026 (taxa de desconto) e 01/01/2027 (fator de localização); ver seções abaixo | buscado; aplicar à sensibilidade depende de decisão do responsável |
| Teste no navegador | **feito em 02/01/2027**: Playwright 1.63.0 e Chromium já estavam no `.venv`; `tests/smoke`: 15 aprovados (278 s) | os testes só são pulados se o site não estiver construído em `site/public` |
| Tempo de transporte | **feito**: ADR-0041 aceito em 27/12/2026; visual aprovado em 29/12/2026 | falta fonte brasileira e valores editáveis |
| Raiz dos dados | documentada no `README.md` e no `STATUS.md`; falta METHODOLOGY e `.env.example` | o `.env.example` está bloqueado para o assistente |

## Depende do responsável

- ~~Aceite dos ADR-0028 a 0031 e do ADR-0041~~ (feito em 15 e 27/12/2026).
- ~~Validação visual do Modelar dinâmico no navegador~~ (aprovada em 29/12/2026).
- Envio das consultas `NOT_SENT` (Petrobras, CPLA, CECAV, produtores, ANP).
- ~~Push e revisão das branches~~ (as 8 branches já estão em `main`; nenhuma apagada).
- M8 (Relatório Técnico 1, prazo 29/03/2027): o assistente pode redigir o rascunho; o texto final é do responsável.

## Limites que continuam

Nenhuma rota aprovada, nenhum custo brasileiro validado, capacidade de recebimento da REPLAN e especificação do CO₂
desconhecidas.

## Fontes levantadas em 27/12/2026

- **Taxa de desconto:** 7,63% ao ano, em termos reais, é o WACC da ANP para o transporte de gás natural no ciclo
  2026-2030 (Decisão de Diretoria 835/2025; Nota Técnica 6/2025/SIM-CTR/SIM/ANP-RJ, SEI 5561426, item 123). Usar para
  duto de CO₂ é **HIPÓTESE**. Texto conferido na
  [nota técnica](https://www.gov.br/anp/pt-br/assuntos/consultas-e-audiencias-publicas/consulta-audiencia-publica/2025/arquivos-consultas-audiencias-publicas-2025/cp-12-2025/sei-5561426-nota-tecnica-6.pdf).
- **Fator de localização Brasil:** não encontrei valor atual de acesso livre; as séries vistas (S&P Global PEP, Intratec)
  são pagas. Segue fora da sensibilidade.

## Fator de localização Brasil: busca de 01/01/2027

Resultado: **não há valor de acesso livre, atual e específico para duto de CO₂ no Brasil.** O fator segue em 1,0 e fora da
sensibilidade do M7 (ADR-0023, item 2). O que foi encontrado, por ordem de utilidade:

| Fonte | O que traz | Limite | Uso |
|---|---|---|---|
| ANP, Nota Técnica 015/2019-SIM, 19/09/2019, *Análise estatística de custos de implantação de oleodutos e gasodutos no Brasil* ([PDF](https://www.gov.br/anp/pt-br/assuntos/movimentacao-estocagem-e-comercializacao-de-gas-natural/estudos-e-notas-tecnicas/ibgn/nt-15-2019-analise-estatistica-custo-dutos.pdf)), **lida no original em 02/01/2027** | 14 gasodutos autorizados de 2004 a 2019: média de US$ 79,42 por metro-polegada (desvio-padrão 45,53); sem 3 valores atípicos (GASCOM, Lateral-Cuiabá, Guapimirim-Comperj), n = 11: US$ 79,67 (desvio-padrão 28,16). Base: custos declarados nos cronogramas físico-financeiros, atualizados a jul/2019 pelo IGP-M e convertidos a R$ 4,00/US$ | dados declarados, com limitação de acurácia reconhecida pela própria nota; gás natural e derivados, não CO₂; dispersão de 35% a 57% da média; valor em US$ depende do câmbio fixo de R$ 4,00; **não traz fator de localização** nem compara com os EUA | referência brasileira de custo unitário de duto (HIPÓTESE para CO₂), não fator |
| Aspen Richardson, *International Construction Cost Factor Location Manual* (2003), via capítulo de custo de capital e repositório GreenEarthX | Brasil 1,14 contra Costa do Golfo dos EUA = 1,00 | dado de 2003; instalação de processo químico, não duto; só fonte secundária vista, manual original não acessado | apenas ordem de grandeza; não usar como valor |
| GO Associados (mesmo anexo, p. 37-38) | cita o "Custo Brasil" (FIESP: +25,4% no preço de bens industriais, 2008-2019) | indicador de bens industriais, não de construção de duto | não usar |

A afirmação, vista em resumo de busca, de que fatores de localização típicos ficam entre 20% e 40% **não foi localizada**
no texto do anexo lido; não registrar como fonte.

Leitura do original (02/01/2027): a razão de 1,13 **não é um fator de localização**. A NT 15/2019 mede só o Brasil; o
"13% acima do teto" vem da consultoria GO Associados, que deflaciona US$ 79,67 (jul/2019) para US$ 61,11 (dez/2005) pelo
CPI dos EUA e compara com o **teto** (US$ 54) de uma faixa de US$ 22 a 54 usada pela ANP no RCM da NTS; a origem dessa faixa
não foi verificada aqui. Comparar com o teto, e não com o centro da faixa, não dá razão contra o custo típico dos EUA.
Portanto o fator segue em 1,0 e fora da sensibilidade. O que a NT permite, sem inventar, é usar US$ 79,67 por
metro-polegada (gasodutos brasileiros, jul/2019, com a incerteza acima) como faixa de **comparação** do CAPEX de duto do
M7, rotulada como HIPÓTESE. Aplicar isso é decisão do responsável.

## Implementado em 02/01/2027, aguardando aceite

- [ADR-0043](../decisions/ADR-0043-referencia-brasileira-de-gasoduto.md): linha de referência brasileira de gasoduto no M7.
- [ADR-0044](../decisions/ADR-0044-pontos-reais-no-mapa-da-rota.md): pontos reais no mapa da rota entre dois pontos.

## Ainda aberto (levantado em 02/01/2027)

- M7: taxa de desconto (7,63% a.a. da ANP, HIPÓTESE), tarifas de transporte, câmbio e uso de faixa existente seguem fora
  da sensibilidade; decisão de 02/01/2027: não incluir a taxa de desconto por ora.
- Origem-destino, fase 2: projeção Albers em JavaScript, cobrança por travessia, validação contra a superfície de 500 m
  de SP, terminais elegíveis.
- Pontos reais: camada 1375 (campos de petróleo), gasodutos existentes da EPE e unidades de conservação.
- Produtos por sumidouro e por componente conectado (roadmap v2, seção 11.2): dependem de L1 e L6.

