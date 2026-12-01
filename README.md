# Rota Livre v5 · demonstração local

Extraia este ZIP em uma pasta própria. Na pasta que contém rodar_v3.py:

```bash
python3 -m venv venv
venv/bin/python -m pip install -r requirements.txt
venv/bin/python rodar_v3.py
```

Abra http://127.0.0.1:8000. No primeiro início com SQLite vazio, o sistema cria duas contas locais: solicitante@demo.test e transportador@demo.test, ambas com senha RotaDemo2026. O pacote começa sem dados pessoais. As contas de demonstração não são criadas no PostgreSQL. O iniciador mantém o nome rodar_v3.py por compatibilidade.

Em **Oportunidades**, ambos os usuários começam no mural completo. A viagem e a carga de exemplo partem de Arapiraca - AL para Maceió - AL sete dias após a criação. Se a data passar, edite a publicação ou crie outra. Alterne **Quero atuar como** para publicar cargas ou oferecer viagens pela mesma conta. Para cotar, atue como transportador, selecione sua viagem e informe o valor no cartão da carga compatível. O dono da carga aceita em Propostas. Entre em janelas distintas para testar simultaneamente.

## Busca e conversas

Em Oportunidades, clique em Usar minha localização, autorize a consulta e confira a cidade de origem sugerida. Preencha o destino e escolha o raio. Também é possível digitar ambas as cidades. Para publicar use o botão de localização no próprio formulário. A permissão requer localhost ou HTTPS. O sistema envia coordenadas arredondadas ao OpenStreetMap e usa o município, sem guardar a posição do dispositivo no banco.

O transportador encontra cargas com coleta e entrega próximas do seu trajeto rodoviário, nessa ordem. O solicitante encontra viagens que passam perto de seus dois municípios. O filtro mede distâncias aproximadas entre os centros municipais e a linha da estrada, não o desvio dirigindo. Geocodificação e rota dependem de internet. Converse pelo anúncio para combinar uma coleta intermediária. A contratação formal continua exigindo rota, data e capacidade compatíveis.

Em dois navegadores, entre com as contas de demonstração. No anúncio da outra pessoa clique em Conversar sobre este anúncio. Envie uma mensagem e abra Conversas na outra conta para responder. Mensagens ficam no banco, acessíveis apenas aos dois participantes; a aba aberta busca novidades a cada cinco segundos.

## Publicação e verificação

O modo local usa SQLite. Para publicar com PostgreSQL configure DATABASE_URL e FRONTEND_ORIGIN no Render e API_URL no build da Vercel. Use frontend como pasta raiz da Vercel. O contrato da API está em docs/openapi.json e /docs. Para rodar a suíte local instale requirements-dev.txt e execute python -m unittest -v. Os diagramas e os registros da disciplina estão em docs/.
