As rotas de backend/main.py verificam o perfil e delegam a lógica aos módulos de domínio.
Identidade fica em identity.py, cargas em loads.py, viagens em fleet.py e consultas do painel em dashboard.py.
matching.py compartilha a mesma regra de rota, peso e volume entre a busca e a cotação.
proposals.py contrata a carga e reduz a capacidade dentro da transação aberta pelo controlador.
repository.py abre conexões, executa a migração e delimita transações. Parametrize o SQL.
Documente entradas e saídas em schemas.py e mantenha docs/openapi.json sincronizado.
Use erros de domínio explícitos, funções com uma responsabilidade e complexidade máxima 10.
Execute python -m unittest -v, ruff check . e o build do frontend antes de propor uma mudança.
