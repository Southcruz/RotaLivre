# RotaLIVRE
## Plataforma de Compartilhamento de Capacidade Ociosa em Fretes

O **RotaLIVRE** é um sistema web desenvolvido para intermediar oportunidades de transporte rodoviário de cargas, conectando solicitantes que necessitam transportar mercadorias a transportadores que possuem disponibilidade de capacidade em seus veículos e trajetos.

A solução tem como finalidade otimizar o aproveitamento da capacidade de transporte disponível, permitindo o cadastro de cargas e viagens, a identificação de oportunidades compatíveis, o envio de propostas comerciais e a comunicação entre os participantes.

O desenvolvimento contempla conceitos de Engenharia de Software, arquitetura de sistemas, desenvolvimento de aplicações web, persistência de dados, integração com serviços geográficos e implantação em infraestrutura de nuvem.

O projeto foi desenvolvido no âmbito da disciplina **Tópicos em Sistemas de Informação**, do curso de Ciência da Computação da Universidade Federal de Alagoas (UFAL).

---

## 1. Contextualização e problemática

O transporte rodoviário de cargas apresenta oportunidades de otimização relacionadas à utilização da capacidade disponível nos veículos. Em determinadas operações, transportadores realizam trajetos sem utilizar integralmente o espaço ou a capacidade de carga, enquanto outros agentes econômicos necessitam contratar serviços de transporte para movimentar suas mercadorias.

A ausência de mecanismos eficientes de conexão entre essas demandas pode resultar em subutilização dos recursos logísticos e dificuldades na identificação de oportunidades de transporte.

Nesse contexto, o RotaLIVRE propõe um ambiente digital centralizado para aproximar solicitantes e transportadores, utilizando informações geográficas, características das cargas, capacidade dos veículos e trajetos disponíveis como parâmetros para identificar possíveis correspondências.

## 2. Objetivos do sistema

### 2.1. Objetivo geral

Desenvolver uma aplicação web destinada ao compartilhamento de capacidade ociosa em fretes, proporcionando mecanismos de publicação, consulta, compatibilidade e negociação de oportunidades de transporte rodoviário.

### 2.2. Objetivos específicos

- Disponibilizar mecanismos de cadastro e autenticação de usuários;
- Permitir a publicação e o gerenciamento de cargas;
- Possibilitar o cadastro de veículos e disponibilização de viagens;
- Implementar mecanismos de busca de oportunidades de transporte;
- Identificar compatibilidade entre cargas, trajetos e capacidade disponível;
- Permitir o envio, a consulta e o aceite de propostas comerciais;
- Disponibilizar recursos de comunicação entre solicitantes e transportadores;
- Organizar as informações necessárias à realização das operações de transporte.

## 3. Escopo funcional

O sistema contempla dois perfis principais de utilização: solicitantes e transportadores.

### 3.1. Solicitantes

Responsáveis pela publicação de cargas que necessitam de transporte. Suas operações incluem:

- Cadastro e autenticação;
- Publicação de cargas;
- Definição dos municípios de origem e destino;
- Consulta de viagens disponíveis;
- Recebimento e consulta de propostas;
- Aceite de propostas;
- Comunicação com transportadores.

### 3.2. Transportadores

Responsáveis pela disponibilização de viagens e pela identificação de cargas compatíveis com seus trajetos e recursos disponíveis. Suas operações incluem:

- Cadastro e autenticação;
- Cadastro de informações de veículos;
- Publicação de viagens;
- Definição de trajetos e capacidade disponível;
- Consulta de cargas compatíveis;
- Envio de propostas comerciais;
- Comunicação com solicitantes.

A aplicação permite alternar o perfil de atuação pela opção **Quero atuar como**, possibilitando que uma mesma conta seja utilizada para disponibilizar viagens e solicitar transportes.

## 4. Funcionalidades implementadas

### 4.1. Autenticação e gerenciamento de usuários

- Autenticação de usuários;
- Identificação dos participantes das operações;
- Controle de acesso às funcionalidades;
- Separação das permissões conforme o contexto de utilização.

### 4.2. Gerenciamento de cargas e viagens

- Cadastro e publicação de cargas;
- Cadastro e publicação de viagens;
- Definição de origem e destino;
- Consulta de oportunidades disponíveis;
- Gerenciamento das publicações.

### 4.3. Busca geográfica

A aplicação disponibiliza mecanismos de pesquisa baseados nos municípios de origem e destino, permitindo a utilização da localização do dispositivo para sugerir a cidade de origem.

Também é possível informar manualmente os municípios e estabelecer um raio de pesquisa.

A implementação utiliza serviços associados ao OpenStreetMap para operações de geocodificação e obtenção de informações geográficas.

### 4.4. Compatibilidade entre cargas e viagens

O mecanismo de compatibilidade identifica oportunidades de transporte considerando a relação geográfica entre as cargas publicadas e os trajetos disponibilizados pelos transportadores.

A busca considera:

- Município de coleta;
- Município de entrega;
- Proximidade geográfica em relação ao trajeto;
- Informações de capacidade e disponibilidade;
- Compatibilidade entre as características da carga e do veículo.

O cálculo geográfico utiliza distâncias aproximadas entre centros municipais e a linha da rota rodoviária. Consequentemente, os resultados não representam necessariamente a distância adicional de deslocamento do veículo por vias efetivamente trafegáveis.

### 4.5. Propostas comerciais

O sistema permite que transportadores apresentem propostas de valores para cargas compatíveis. Os solicitantes podem consultar as propostas recebidas e realizar o aceite por meio da interface disponibilizada.

### 4.6. Comunicação entre usuários

A aplicação disponibiliza conversas vinculadas às publicações, permitindo a comunicação entre os participantes interessados em determinada oportunidade.

As mensagens são persistidas no banco de dados e disponibilizadas aos respectivos participantes. A atualização da interface ocorre por consultas periódicas, realizadas em intervalos de cinco segundos.

---

## 5. Arquitetura de software

O projeto arquitetural do RotaLIVRE foi elaborado considerando os requisitos funcionais e os atributos de qualidade necessários ao funcionamento da aplicação.

Entre os principais atributos considerados estão:

| Atributo | Diretriz arquitetural |
|---|---|
| Segurança | Autenticação e autorização das operações no backend. |
| Consistência | Integridade das operações de propostas e contratações. |
| Desempenho | Otimização das consultas e mecanismos de compatibilidade. |
| Escalabilidade | Possibilidade de evolução dos componentes conforme a demanda. |
| Disponibilidade | Confiabilidade na execução e no acompanhamento das operações. |
| Manutenibilidade | Separação de responsabilidades e organização modular. |
| Usabilidade | Simplificação dos processos de cadastro, consulta e negociação. |

### 5.1. Estilo arquitetural

A proposta arquitetural para o MVP utiliza o padrão **Monólito Modular**, no qual as funcionalidades do backend são organizadas em módulos com responsabilidades específicas, mantendo uma aplicação centralizada para processamento das requisições.

A comunicação entre a aplicação web e o backend ocorre por meio de uma API REST, enquanto o armazenamento das informações é realizado em um banco de dados relacional.

A escolha desse modelo considera o escopo do MVP, o tamanho da equipe, a complexidade operacional e a necessidade de manter a consistência das operações transacionais.

A arquitetura também permite uma possível extração de módulos para serviços independentes caso requisitos futuros de escalabilidade justifiquem essa evolução.

### 5.2. Organização lógica

A organização arquitetural contempla os seguintes módulos:

| Módulo | Responsabilidade |
|---|---|
| Identidade e Acesso | Gerenciamento de contas, autenticação e permissões. |
| Cargas | Cadastro e gerenciamento das cargas disponíveis. |
| Frota e Rotas | Gerenciamento de veículos, capacidades e viagens. |
| Compatibilidade | Identificação de oportunidades de transporte. |
| Propostas | Gerenciamento do envio e aceite de propostas. |
| Transportes | Controle dos estados e acompanhamento das operações. |
| Histórico | Consulta de operações anteriores. |
| Reputação e Notificações | Avaliações e comunicação com os usuários. |
| Administração | Indicadores e funcionalidades administrativas. |

Os módulos de histórico, reputação, notificações e administração integram a organização arquitetural proposta para a evolução do sistema, não representando necessariamente funcionalidades concluídas no protótipo atual.

### 5.3. Modelo C4

O projeto utiliza o modelo C4 como referência para representar a arquitetura de software em diferentes níveis de abstração, permitindo identificar os atores, os contêineres e os componentes responsáveis pelo processamento das funcionalidades.

Os principais contêineres considerados são:

- **Aplicação Web:** disponibiliza as interfaces de interação e os fluxos operacionais;
- **API Backend:** processa requisições, aplica regras de negócio e gerencia operações;
- **Banco de Dados Relacional:** mantém os registros necessários à persistência das informações;
- **Adaptador de Notificações:** componente previsto para integrações futuras com serviços externos.

### 5.4. Componente de compatibilidade (Matching)

O componente de compatibilidade possui a responsabilidade de identificar cargas adequadas às viagens e à capacidade disponível dos veículos.

Sua organização conceitual considera:

| Componente | Responsabilidade |
|---|---|
| CompatibilityController | Recebimento e validação das solicitações de consulta. |
| CompatibilityService | Coordenação do processamento e organização dos resultados. |
| CompatibilityPolicy | Aplicação das regras de compatibilidade. |
| CargoRepository | Consulta das cargas e de seus estados. |
| RotaRepository | Consulta das rotas, veículos e capacidades disponíveis. |

O fluxo lógico compreende o recebimento da solicitação, a recuperação dos dados necessários, a aplicação das regras de compatibilidade e a apresentação dos resultados.

---

## 6. Tecnologias e infraestrutura

A solução utiliza ferramentas e serviços destinados ao desenvolvimento, à persistência de dados, à integração geográfica e à disponibilização da aplicação.

### 6.1. Tecnologias e serviços identificados

| Tecnologia / Serviço | Finalidade |
|---|---|
| Python | Desenvolvimento e execução do backend. |
| SQLite | Persistência de dados no ambiente local de demonstração. |
| PostgreSQL | Sistema gerenciador de banco de dados do ambiente publicado. |
| Neon | Infraestrutura de hospedagem do PostgreSQL. |
| Vercel | Hospedagem e disponibilização do frontend. |
| Render | Hospedagem e execução do backend. |
| OpenStreetMap | Serviços de apoio à geocodificação e informações geográficas. |
| Git | Controle de versão do código-fonte. |
| GitHub | Hospedagem do repositório e gerenciamento do desenvolvimento. |

### 6.2. Infraestrutura de implantação

A implantação utiliza serviços independentes para disponibilização dos componentes da aplicação:

| Componente | Serviço | Responsabilidade |
|---|---|---|
| Frontend | Vercel | Disponibilização da interface web. |
| Backend | Render | Execução da API e processamento das requisições. |
| Banco de dados | Neon | Persistência dos dados em PostgreSQL. |

A comunicação entre frontend e backend é realizada por meio do endereço da API configurado durante a compilação da aplicação.

---

## 7. Estrutura de execução

O projeto disponibiliza um ambiente local de demonstração utilizando SQLite, permitindo executar a aplicação sem a necessidade de configurar previamente uma instância externa de PostgreSQL.

### 7.1. Pré-requisitos

- Python instalado;
- Git instalado, para clonagem do repositório;
- Terminal ou PowerShell;
- Conexão com a internet para os recursos geográficos.

### 7.2. Clonagem do repositório

```bash
git clone https://github.com/Southcruz/RotaLivre.git
```

Acesse o diretório do projeto:

```bash
cd RotaLivre
```

### 7.3. Criação do ambiente virtual

No Windows, utilizando PowerShell:

```powershell
python -m venv venv
```

### 7.4. Instalação das dependências

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 7.5. Inicialização da aplicação

```powershell
.\venv\Scripts\python.exe rodar_v3.py
```

Após a inicialização, a aplicação estará disponível no endereço:

```text
http://127.0.0.1:8000
```

**Observação:** o arquivo `rodar_v3.py` mantém sua nomenclatura por compatibilidade com a estrutura atual do projeto.

---

## 8. Ambiente de demonstração

Na primeira inicialização com um banco SQLite vazio, o sistema cria duas contas locais destinadas à demonstração das funcionalidades.

| Perfil | Credencial |
|---|---|
| Solicitante | solicitante@demo.test |
| Transportador | transportador@demo.test |

Senha compartilhada:

```text
RotaDemo2026
```

As contas de demonstração são criadas exclusivamente no ambiente SQLite local e não são provisionadas automaticamente no PostgreSQL.

O ambiente inicial utiliza publicações de exemplo com origem em Arapiraca - AL e destino em Maceió - AL, programadas para sete dias após a criação.

Caso a data de uma publicação de demonstração esteja expirada, será necessário atualizar suas informações ou cadastrar uma nova publicação.

Para testar os fluxos de negociação e comunicação simultaneamente, recomenda-se utilizar sessões distintas do navegador, autenticando cada uma com um perfil diferente.

---

## 9. Geolocalização e serviços externos

A funcionalidade de localização utiliza recursos externos para identificar municípios e obter informações geográficas necessárias às pesquisas de compatibilidade.

A utilização da geolocalização do dispositivo depende de autorização explícita do navegador e requer um contexto seguro, como `localhost` ou HTTPS.

As coordenadas encaminhadas ao OpenStreetMap são arredondadas para reduzir a precisão da informação compartilhada. O sistema utiliza o município identificado, sem armazenar a posição original do dispositivo no banco de dados.

A execução das operações de geocodificação e consulta geográfica depende de conectividade com a internet e da disponibilidade dos serviços externos utilizados.

---

## 10. Segurança e integridade dos dados

A arquitetura considera mecanismos de segurança e integridade para proteger as operações realizadas na plataforma.

As principais diretrizes incluem:

- Autenticação e autorização no backend;
- Proteção das credenciais por mecanismos de hash;
- Validação das operações de acordo com as permissões do usuário;
- Controle de consistência nas operações de propostas e contratações;
- Prevenção de contratações simultâneas duplicadas para uma mesma carga;
- Utilização de variáveis de ambiente para configurações sensíveis;
- Restrição do acesso às conversas aos respectivos participantes.

As operações críticas devem preservar a integridade dos registros, especialmente nos processos de envio, aceite e contratação de propostas.

---

## 11. Testes e documentação técnica

O projeto contempla uma estrutura de documentação e testes destinada a apoiar a manutenção, a validação e a evolução da aplicação.

### 11.1. Documentação da API

O contrato da API está disponível em:

- `docs/openapi.json`: especificação OpenAPI;
- `/docs`: interface interativa para consulta da documentação dos endpoints.

### 11.2. Execução dos testes

As dependências adicionais para desenvolvimento e testes estão especificadas em `requirements-dev.txt`.

Para instalá-las:

```bash
python -m pip install -r requirements-dev.txt
```

Para executar a suíte de testes:

```bash
python -m unittest -v
```

A validação deve contemplar especialmente as regras de negócio relacionadas à autenticação, permissões, compatibilidade de cargas e veículos, propostas e transições de estado.

### 11.3. Documentação complementar

O diretório `docs/` concentra os materiais técnicos e registros relacionados à documentação e à arquitetura do sistema.

---

## 12. Configuração para implantação

A execução no ambiente publicado utiliza PostgreSQL e requer a configuração das variáveis de ambiente correspondentes.

| Variável | Descrição |
|---|---|
| `DATABASE_URL` | String de conexão com a instância PostgreSQL. |
| `FRONTEND_ORIGIN` | Origem autorizada para comunicação com o frontend. |
| `API_URL` | Endereço da API utilizado na compilação do frontend. |

### 12.1. Backend

O backend deve ser configurado no Render, utilizando a variável `DATABASE_URL` para estabelecer a conexão com o PostgreSQL e `FRONTEND_ORIGIN` para definir a origem autorizada do frontend.

### 12.2. Frontend

O frontend deve ser configurado na Vercel, utilizando o diretório `frontend` como raiz do projeto e definindo `API_URL` com o endereço correspondente ao backend publicado.

**Recomendação de segurança:** informações de autenticação, credenciais e demais parâmetros sensíveis devem ser armazenados exclusivamente em variáveis de ambiente, não devendo ser versionados no Git ou inseridos em arquivos públicos do repositório.

---

## 13. Evolução arquitetural

A estrutura proposta permite a evolução gradual do sistema sem exigir, inicialmente, a adoção de uma infraestrutura distribuída de maior complexidade.

Entre as possibilidades de evolução estão:

- Aprimoramento do mecanismo de compatibilidade geográfica e operacional;
- Implementação de histórico de transportes;
- Desenvolvimento de mecanismos de avaliação e reputação;
- Integração com serviços de notificação;
- Implementação de funcionalidades administrativas;
- Aprimoramento do acompanhamento das operações;
- Otimização das consultas e dos mecanismos de persistência;
- Avaliação da extração de módulos para serviços independentes, caso a demanda justifique.

Essas possibilidades estão condicionadas à evolução dos requisitos e à validação de sua necessidade técnica.

---

## 14. Organização acadêmica

**Instituição:** Universidade Federal de Alagoas (UFAL)  
**Curso:** Bacharelado em Ciência da Computação  
**Disciplina:** Tópicos em Sistemas de Informação  
**Docente:** Prof. Patrick Brito

### Equipe de desenvolvimento

- Igor Silva;
- Jhony Santos;
- Karleandro Silva;
- Mayara Barbosa;
- Rian Carlos.

---

## 15. Repositório

O código-fonte e os materiais de desenvolvimento estão disponíveis publicamente no GitHub:

**Repositório:** https://github.com/Southcruz/RotaLivre

**Link Vercel:** https://rotalivre-frontend-inky.vercel.app/

**Link Render /health:** https://rotalivre-hj29.onrender.com/health

---

## 16. Considerações finais

O RotaLIVRE constitui uma aplicação de Sistemas de Informação voltada à otimização do compartilhamento de capacidade ociosa no transporte rodoviário de cargas.

Sua implementação integra mecanismos de publicação, consulta geográfica, compatibilidade de oportunidades, negociação e comunicação, utilizando uma arquitetura orientada à separação de responsabilidades e à integridade das operações.

O projeto também estabelece uma base técnica para a evolução incremental da plataforma, considerando aspectos de manutenibilidade, segurança, desempenho e escalabilidade.

**RotaLIVRE — Plataforma de Compartilhamento de Capacidade Ociosa em Fretes.**
