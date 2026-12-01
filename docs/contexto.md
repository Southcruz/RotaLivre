# Escopo priorizado proposto para a demonstração
Identificadores abaixo são locais ao protótipo. Apenas a HU06 tem correspondência explícita no PDF recebido.
O acesso por perfil é pré-requisito das cinco histórias.
| Ordem | História | Critério de aceite |
|---|---|---|
|1|Como solicitante, quero publicar uma carga.|Dados positivos e rota preenchida geram uma carga aberta visível no meu painel.|
|2|Como transportador, quero registrar veículo e viagem.|O painel mostra a rota e a capacidade inicial informada em kg e litros.|
|3 (HU06)|Como transportador, quero encontrar cargas compatíveis.|Origem e destino coincidem, peso e volume cabem e a carga está aberta. Uma carga acima de qualquer limite fica de fora.|
|4|Como transportador, quero cotar o frete.|Um preço positivo aparece no painel do dono da carga. Segunda proposta da mesma viagem para a mesma carga retorna 409.|
|5|Como solicitante, quero aceitar uma proposta.|Apenas o dono aceita. Dois aceites simultâneos da mesma carga produzem um contrato. Sem capacidade, o aceite falha e a carga permanece aberta.|
## Requisitos e decisões
A base de elicitação disponível é a apresentação arquitetural enviada. A equipe deve registrar como levantou originalmente as histórias e incluir o link real do quadro priorizado.
Consistência pressiona o aceite: a mesma carga só admite um transporte. Segurança pressiona a publicação e o aceite: ambas exigem identificação do solicitante. Desempenho pressiona HU06: o filtro por rota e disponibilidade começa no banco.
ADR-001 (proposta do grupo, adotada nesta implementação): monólito modular com API REST e banco relacional.
Equipe pequena e prazo acadêmico favoreceram transações locais e uma implantação. A alternativa de microsserviços permite escalar a busca isoladamente, mas exigiria coordenação distribuída e mais monitoramento. Custo aceito: escalar toda a API.
ADR-002 (decisão de implementação para validação): capacidade por viagem em kg e litros inteiros, preço em centavos. Uma transação reduz capacidade e cria o transporte. Permite testar limites exatos. O MVP usa origem e destino exatos, sem trechos intermediários nem sincronização entre viagens do mesmo veículo.
## Contrato
Consulte openapi.json e /docs na API. Cadastro, carga, viagem e proposta retornam 201.
Login inválido ou sessão ausente retorna 401, perfil incorreto 403, aceite inexistente ou de terceiro 404, duplicidade ou indisponibilidade 409, formato inválido 422.
## Registro de IA
Pedido real do usuário: “precisamos implementar isso aqui agora”, acompanhado do modelo da disciplina e da apresentação arquitetural anterior. Ferramenta: ChatGPT/Codex. Esta versão do código e dos testes foi produzida com IA. O grupo deve registrar revisão, mudanças e contribuições efetivas em seus commits. O prompt histórico de comparação arquitetural não foi fornecido.

## Mapeamento para demonstração
| História | Entrada principal | Regra no código | Evidência automatizada |
|---|---|---|---|
| Publicar carga | POST /cargo | loads.register e schemas.Cargo | test_invalid_values, test_isolated_dashboard |
| Cadastrar viagem | POST /trips | fleet.register e schemas.Trip | test_complete_contracting |
| Buscar (HU06) | GET /trips/{key}/matches | matching.list_matches | test_matching |
| Ofertar | POST /offers | proposals.submit, matching.compatible | test_complete_contracting |
| Aceitar | POST /offers/{key}/accept | proposals.accept | test_concurrent_accept, test_capacity_rollback |
O controlador HTTP está em main.py. A política de compatibilidade é uma consulta parametrizada
compartilhada por busca e cotação. A versão Python materializa os componentes como módulos e funções.
A rota é um par ordenado de municípios. O cadastro do veículo fica vinculado à viagem.
O solicitante possui cargas. O transportador possui viagens. Cada proposta liga uma carga a uma viagem.
Uma carga admite várias propostas e no máximo uma contratação; uma viagem pode levar várias cargas até o limite restante.

## Evidências e retrospectiva técnica da revisão
Na primeira versão, o aceite devolvia 409, mas o OpenAPI não descrevia esse resultado. Corrigimos os
schemas e adicionamos um teste que compara o contrato exportado com as rotas em execução.
O backend podia iniciar em SQLite no Render quando DATABASE_URL faltava. Adicionamos a validação
de produção, o nome do motor em /health e um teste para a configuração ausente.
A suíte anterior sempre selecionava SQLite. Agora TEST_DATABASE_URL permite repetir os mesmos
testes em schemas PostgreSQL descartáveis. Esses três casos são observações da revisão técnica.
A equipe ainda precisa documentar sua participação e as mudanças que revisou ou realizou.
