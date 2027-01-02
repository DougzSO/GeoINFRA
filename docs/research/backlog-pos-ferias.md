# Próximos passos levantados em 26/12/2026

Não substitui o plano v3 (fora do repositório) nem o `STATUS.md`. Lista o que foi visto na conferência desta data.

## Pode ser feito sem decisão do responsável

| Item | Entrega | Observação |
|---|---|---|
| M7 no portal | **feito em 28/12/2026 (`01204ed`)** | aprovado visualmente pelo autor em 29/12/2026 |
| M7, faixas | fontes buscadas em 27/12/2026 (taxa de desconto) e 01/01/2027 (fator de localização); ver seções abaixo | buscado; aplicar à sensibilidade depende de decisão do responsável |
| Teste no navegador | instalar Playwright e rodar `tests/smoke` | hoje são pulados; instalar dependência pede autorização |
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
| ANP, Nota Técnica 15/2019-SIM, citada pela GO Associados (CP 11/2026, anexo 4, p. 4 e 38: [PDF](https://www.gov.br/anp/pt-br/assuntos/consultas-e-audiencias-publicas/consulta-audiencia-publica/2026/arquivos/cp-11-2026/nts-anexo-4-relatorio-consultoria-go.pdf)) | custo médio de gasodutos brasileiros de US$ 61,11 por metro-polegada (preços de 2005), cerca de 13% acima do teto de US$ 54 por metro-polegada do parâmetro de referência dos EUA (faixa US$ 22 a 54) | gás natural, não CO₂; vem de documento de terceiro (consultoria contratada pela NTS) que cita a ANP; a NT 15/2019 em si **não foi lida**; razão contra o teto, não contra a média dos EUA | candidata a faixa de sensibilidade (HIPÓTESE), após ler a NT original |
| Aspen Richardson, *International Construction Cost Factor Location Manual* (2003), via capítulo de custo de capital e repositório GreenEarthX | Brasil 1,14 contra Costa do Golfo dos EUA = 1,00 | dado de 2003; instalação de processo químico, não duto; só fonte secundária vista, manual original não acessado | apenas ordem de grandeza; não usar como valor |
| GO Associados (mesmo anexo, p. 37-38) | cita o "Custo Brasil" (FIESP: +25,4% no preço de bens industriais, 2008-2019) | indicador de bens industriais, não de construção de duto | não usar |

A afirmação, vista em resumo de busca, de que fatores de localização típicos ficam entre 20% e 40% **não foi localizada**
no texto do anexo lido; não registrar como fonte.

Decisão pendente do responsável: manter 1,0 (padrão atual) ou abrir uma faixa de sensibilidade com a razão de 1,13, depois
de ler a NT 15/2019 na ANP. Nenhuma das fontes vale como custo brasileiro validado.
