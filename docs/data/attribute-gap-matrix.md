# Matriz de atributos disponíveis e lacunas — GeoINFRA

**Atualização:** 03/12/2026  
**Uso:** orientar auditoria de fontes e requisitos do modelo; esta matriz não presume que todos os campos listados estejam disponíveis publicamente.

## 1. Dutoviário — camada EPE de gasodutos de transporte

| Informação | Situação na camada identificada | Relevância | Lacuna/ação |
|---|---|---|---|
| Geometria linear | Declarada e visualizada | Localização e triagem de corredores | Validar topologia, completude e precisão |
| Nome/ID | Campos identificados | Identificação e rastreabilidade | Confirmar estabilidade do ID entre edições |
| Categoria | Campo identificado | Distinguir existente, previsto, indicativo e autorizado | Confirmar semântica e data de status |
| Diâmetro | Campo identificado | Triagem dimensional | Confirmar unidade, nulos e significado |
| Extensão | Campo identificado | Triagem de comprimento | Comparar com comprimento derivado da geometria |
| Origem/destino | Campos identificados | Conectividade indicativa | Validar se são instalações, municípios ou referências administrativas |
| Pressão máxima | Campo identificado | Contexto de operação | Não equivale a pressão de projeto ou condição segura para CO₂ |
| Transportadora | Campo identificado | Identificar operador | Confirmar entidade e período de validade |
| Material/espessura | Não confirmados na camada auditada | Integridade e compatibilidade | Buscar outras fontes ou consulta ao operador |
| Capacidade disponível | Não confirmada | Dimensionamento e roteamento | Buscar dados operacionais específicos |
| Idade/inspeção/integridade | Não confirmadas | Requalificação | Necessita dados de engenharia/operador |

## 2. CO₂ e contaminantes

| Parâmetro | Unidade possível (aprovar convenção) | Uso | Fonte/decisão pendente |
|---|---|---|---|
| Fração molar de CO₂ | fração molar ou % mol | Composição | Baseline e fonte técnica |
| Contaminantes | fração molar, % mol ou ppm | Fase, corrosão e especificação | Lista e limites por cenário |
| Pressão | bar ou MPa | Estado e energia | Condições de contorno |
| Temperatura | K ou °C | Propriedades | Condições de contorno |
| Vazão mássica | kg/s ou t/h | Dimensionamento | Perfil e demanda de projeto |
| Densidade/viscosidade | kg/m³; Pa·s | Cálculo hidráulico | Equação de estado/método |
| Fase | classificação com critério | Separar cenários gasosos/densos | Envelope operacional aprovado |

## 3. Outros modais

| Modal | Geometria básica | Atributos operacionais a levantar | Conexão intermodal necessária |
|---|---|---|---|
| Rodoviário | segmentos de rede, acessos, terminais | classe, restrições, capacidade, veículo, pedágio | acessos e instalações de carga/descarga |
| Ferroviário | linhas, pátios, terminais | bitola, operador, situação, capacidade, composição | pátios e terminais compatíveis |
| Aquaviário | trechos navegáveis, portos e terminais | navegabilidade, calado, sazonalidade, capacidade | instalações e condições de transferência |

## 4. Economia

Todo item de custo precisa conter valor, unidade, moeda, ano-base, região, escala, fonte, página/tabela, fronteira de escopo, normalização e incerteza. Nenhum benchmark deve ser inserido sem esses campos.
