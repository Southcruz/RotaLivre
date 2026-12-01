# Rota Livre
Protótipo acadêmico para negociar espaço ocioso em fretes. Requer Python 3.11+.
## Rodar no Linux
Na pasta que contém este README, execute:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python -m backend.seed
uvicorn backend.main:app --port 8000
```
Em outro terminal, na mesma pasta:
```bash
python3 -m http.server 8001 --directory frontend
```
Abra http://localhost:8001. Contrato interativo em http://localhost:8000/docs.
Use exatamente localhost para corresponder à origem CORS local.
O modo local usa SQLite. DATABASE_URL seleciona PostgreSQL. Migração inicial idempotente aplicada na inicialização.
## Demonstração em quatro minutos
1. Abra duas sessões independentes do navegador. Crie a conta de solicitante em uma e a de transportador na outra.
2. No painel do solicitante, publique uma carga Arapiraca → Maceió com 100 kg e 50 litros para uma data futura.
3. No painel do transportador, cadastre um furgão com capacidade de 1.000 kg e 400 litros. Publique uma viagem para a mesma rota e data, disponibilizando 150 kg e 80 litros.
4. Selecione a viagem em “Cargas compatíveis” e envie uma proposta de R$ 90,00. Atualize o painel do solicitante e aceite a proposta.
5. Atualize o painel do transportador e confira 50 kg e 30 litros restantes. Verifique também /health.
## Publicação nas contas da equipe
Crie um PostgreSQL Neon e guarde a string de conexão com TLS em DATABASE_URL.
Envie esta pasta a um repositório da equipe. No Render use render.yaml e configure DATABASE_URL
e FRONTEND_ORIGIN (origem HTTPS exata da Vercel, sem barra final). Aplique o seed com
python -m backend.seed em ambiente com DATABASE_URL configurada. Não compartilhe a string.
Na Vercel importe a pasta frontend como raiz, preset Other, API_URL com a origem HTTPS do Render.
O build gera dist/config.js. Reimplante o frontend se trocar a URL.
Verifique /health e refaça a demonstração pelas URLs públicas antes de apresentar.
## Verificar
python -m unittest -v usa banco temporário SQLite. ruff check . verifica nomes e complexidade.
Os três serviços externos ainda precisam ser validados nas contas do grupo.

### Verificação automatizada
A suíte contém 16 testes e verifica também o contrato OpenAPI exportado, incluindo os modelos de resposta do mercado de fretes (/market). Para executar no PostgreSQL,
configure TEST_DATABASE_URL apontando para um banco **de testes** com permissão para criar schemas
e execute `python -m unittest -v`. Cada teste cria e remove seu próprio schema. DATABASE_URL é reservada à aplicação.
A CI em .github/workflows/qualidade.yml instala o Ruff e executa a suíte em SQLite e PostgreSQL 16.
Para o GitHub reconhecer o workflow, coloque o conteúdo desta pasta na raiz do repositório, incluindo .github.

O último passo da CI inicia a API e serve o frontend compilado em uma instância descartável para
testar a demonstração com duas sessões Chromium. Para repetir esse passo localmente, use um banco de teste
novo, inicie a API e o frontend nas portas 8000 e 8001, instale
`pip install playwright`, execute `python -m playwright install chromium` e então
`python scripts/demo_browser.py`. O roteiro cria contas e cargas fictícias nessa instância.

O Render usa APP_ENV=production. Uma DATABASE_URL ausente interrompe a inicialização.
No deploy, /health deve retornar {"status":"ok","database":"postgresql"}.
Valide também o saldo da viagem depois de aceitar uma proposta pelo site público.

## Interface web (atualização visual)

A interface foi reorganizada em um painel responsivo inspirado em aplicativos de mobilidade, com navegação por Visão geral, Minhas publicações, Oportunidades, Propostas e Garagem. O mapa interativo usa Leaflet e dados do OpenStreetMap; a busca de cidades utiliza Nominatim e o traçado/estimativa de rota utiliza OSRM. Esses serviços de mapas são externos e exigem conexão com a internet. A atribuição © OpenStreetMap é exibida no mapa.

Para visualizar uma rota, selecione uma publicação no painel ou preencha origem e destino no formulário e clique em **Visualizar rota**. Informe município e estado nas localidades de origem e destino (por exemplo, Arapiraca - AL e Maceió - AL). O sistema padroniza acentos, caixa e espaços para evitar que diferenças de digitação impeçam o matching.

### Vitrine de viagens disponíveis

Solicitantes podem consultar `GET /market/trips/available` para visualizar viagens
publicadas por outros transportadores com capacidade restante e data futura. A vitrine
não exige que o solicitante já tenha cadastrado uma carga. Para visualizar viagens
compatíveis com uma carga específica, continue usando `GET /market/feed/{id-da-carga}`.
O envio de propostas continua seguindo a regra atual do sistema: transportadores
apresentam propostas para cargas compatíveis.


### Fluxo de publicações e propostas (revisão)

- **Minhas publicações** lista todos os pedidos do solicitante e todas as viagens do transportador, com estado e capacidade/data.
- Pedidos abertos e viagens ainda não contratadas podem ser editados. Pedidos contratados e viagens com frete já aceito ficam bloqueados para edição.
- **Minhas propostas** mostra propostas enviadas pelo transportador e recebidas pelo solicitante, com status, valor, rota, datas e identificação da outra parte.
- Antes de aceitar uma proposta, a API valida novamente rota, data, peso, volume e disponibilidade. Se o pedido ou a viagem tiver sido editado e a proposta não for mais compatível, a contratação é recusada com mensagem clara.
- A busca usa localidade de origem e destino, data, peso e volume. A comparação de localidades ignora acentos, caixa e espaços; ainda exige a mesma origem e o mesmo destino, sem inferir cidades próximas ou rotas intermediárias.
- Endpoints de edição: `PUT /market/loads/{id}` e `PUT /market/trips/{id}`.

A suíte automatizada foi ampliada para cobrir os dois perfis, edição, propostas enviadas/recebidas, localidades com e sem acento e bloqueio de propostas desatualizadas. Execute `python -m pytest -q`.
