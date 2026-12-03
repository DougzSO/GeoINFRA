# Ciclo de vida de cenários, execuções e resultados

## 1. Entidades distintas

- **Scenario:** definição do problema logístico, seus endpoints, fluido,
  vazão, modais candidatos, restrições, premissas e evidências.
- **Run:** tentativa identificada de executar um cenário com um método,
  versão de motor e snapshot imutável das entradas.
- **Result:** rotas, geometrias, métricas, artefatos, avisos e proveniência
  produzidos por uma execução.

Criar um registro `not_executed` não executa algoritmos e não produz rotas.

## 2. Armazenamento no protótipo

O portal estático usa IndexedDB, separado por origem do navegador. Os dados
não são sincronizados entre `localhost`, GitHub Pages ou computadores.
Exportar/importar JSON é o mecanismo atual para cópia de segurança e troca.

A biblioteca local mostra até 50 itens por consulta, com busca. A sobreposição
cartográfica apresenta apenas um cenário selecionado por vez para evitar
poluição visual. Cenários arquivados não entram na seleção padrão.

## 3. Localização de endpoints

Origem e destino podem receber coordenadas aproximadas em EPSG:4326 pelo mapa.
A seleção não faz geocodificação reversa, associação automática a instalações,
encaixe (snap) em linhas, validação de acesso ou associação a nós topológicos.
`node_id` permanece nulo até existir inventário de nós e regras de conectividade.

## 4. Execuções e resultados

Cada run contém `inputs_snapshot`, `execution` e `outputs`. O estado inicial
`not_executed` deve manter listas `routes` e `metrics` vazias. Uma execução
futura precisa registrar método, versão, timestamps, avisos e proveniência.

Não atualizar o cenário original ao executar: resultados pertencem à run.

## 5. Escala e colaboração

IndexedDB serve ao protótipo individual, não a colaboração multiusuário.
Quando houver requisito de login, sincronização, permissões, auditoria e execução
server-side, avaliar FastAPI e PostgreSQL/PostGIS. Não introduzir backend antes
de definir usuários, papéis, retenção, volume e requisitos de implantação.

## 6. Regras de apresentação cartográfica

A camada de ativos de infraestrutura é independente das camadas dos cenários.
No protótipo, somente os pontos de origem/destino do cenário selecionado podem
ser exibidos. Resultados de rotas devem ser ativados separadamente por run.
Não desenhar todos os cenários e todas as execuções por padrão.
