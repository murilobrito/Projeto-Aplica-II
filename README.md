# EcoTriall

Lixeira inteligente de triagem de recicláveis para cooperativas de catadores. Um dispositivo
com câmera identifica o tipo do material descartado (e, no segundo semestre, estima a
qualidade/contaminação), enquanto uma plataforma web acompanha o volume, a composição e o
valor estimado do material coletado.

O diferencial frente às soluções comerciais, voltadas a grandes usinas, é cruzar **tipo** e
**qualidade** — o fator que define o preço de venda e, portanto, a renda da cooperativa.

Projeto das disciplinas de Projeto Aplicado I e II (PUC-Campinas).

## Como funciona

- **Estação de triagem** (`/captura`): roda no computador acoplado à câmera. O catador vê a
  classificação na hora, confirma ou corrige, e acompanha o turno — itens, mix e valor.
- **Painel do coordenador** (`/gestao`): dashboard, composição, relatórios, dispositivos,
  equipe, usuários e configuração de categorias e preços.
- O modelo de visão computacional roda como um serviço separado, consultado pelo back-end por
  HTTP. Enquanto ele não está no ar, o back-end usa um mock e nada fica parado.

## Tecnologias

- **Front-end:** React, TypeScript, Vite e Tailwind CSS.
- **Back-end:** FastAPI (Python), SQLModel e autenticação por JWT. Banco PostgreSQL (hospedado no Supabase), com SQLite como alternativa para rodar local.
- **Modelo:** YOLO (Ultralytics) / PyTorch, mantido no repositório `ecotriall-api`.

## Rodando o projeto

São duas partes — back-end e front-end. Deixe as duas rodando ao mesmo tempo.

Pré-requisitos: Python 3.11+ e Node.js 18+.

### Back-end (porta 8000)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --port 8000
```

Use `python -m pip` e `python -m uvicorn`, e não `pip` e `uvicorn` direto: os atalhos `.exe` da
`.venv` guardam o caminho absoluto de onde ela foi criada e param de funcionar se a pasta do
projeto for movida ou renomeada. Se isso acontecer, apague a pasta `.venv` e crie de novo.

Antes de rodar, copie o `.env.example` para `.env`. O banco é definido pela variável
`DATABASE_URL`: sem mexer, ele usa um SQLite local; para o PostgreSQL, cole ali a string de
conexão do Supabase. No primeiro boot o banco é criado e populado com dados de demonstração.
A documentação da API fica em <http://localhost:8000/docs>.

### Front-end (porta 5173)

Em outro terminal, na raiz do repositório:

```powershell
npm install
npm run dev
```

Depois abra <http://localhost:5173>.

## Acessando o site

- **Painel do coordenador:** entre em <http://localhost:5173> com uma conta de teste. No modo
  local (`AUTH_PROVIDER=local`) a senha é a do `SEED_PASSWORD` do `.env`, ou `123456` se você
  não definir:
  - `gerente@ecotriall.com` — acesso total
  - `coordenador@ecotriall.com` — operação do dia a dia
- **Estação de triagem:** <http://localhost:5173/captura> (não exige login e não grava nada).
  Quem entra com uma conta tem as coletas registradas na própria cooperativa.

> A câmera só abre em `https://` ou em `localhost`. Para usar o celular como câmera, deixe-o
> como webcam do computador (apps como Iriun ou DroidCam, ou o recurso nativo do Windows) e
> escolha a câmera no seletor da própria tela de captura.

## De onde vêm os números

Todas as telas leem do banco; nenhum número fica no código do front. Se a API não responde, a tela
mostra o erro e um botão de tentar de novo, em vez de valores de exemplo.

- **Itens, mix, correções, precisão, sequência de dias e ranking da equipe** são calculados a
  partir das tabelas `coleta` e `correcao`, em janelas de 7, 30 e 90 dias (dia de Brasília).
- **Peso (kg) e valor** são estimativas, porque o MVP não tem balança: cada item vale o peso médio
  do seu material (`PESO_MEDIO_KG` em `backend/app/estatisticas.py`) e o valor usa o preço base
  da cooperativa. Quando existir balança, grave o peso real em `coleta.peso_kg` e ele passa a valer.
- **Bateria e sinal das lixeiras** ainda são valores gravados na tabela `dispositivo`, sem
  sensor; já a atividade e as triagens do dia vêm das coletas de cada lixeira.

As janelas olham para trás a partir de hoje, então dados antigos deixam de aparecer. Para ter
movimento recente (por exemplo, antes de uma apresentação), gere coletas de demonstração:

```powershell
python -m scripts.popular_demo                # 45 dias, cerca de 60 itens por dia por cooperativa
python -m scripts.popular_demo --remover      # apaga só o que esse script gerou
```

Rodar o back uma vez com o `.env` do Supabase cria no banco as colunas novas; faça isso antes de
publicar no Vercel, que não altera o banco.

## Autenticação

Em produção o login passa pelo **Supabase Auth**: ele guarda as senhas, limita tentativas e
emite as sessões. A API só confere o token e decide, pela tabela `usuario`, o perfil e a
cooperativa de quem acessa. Como o Supabase pede e-mail, cada usuário vira
`<id>@login.ecotriall.app` lá dentro (por exemplo `rv-1025@login.ecotriall.app`), e a tela de
login continua aceitando o e-mail de contato ou o ID. Nenhum e-mail é enviado.

Toda conta nasce com uma senha provisória aleatória, mostrada uma única vez a quem a criou, e
o primeiro acesso leva direto à troca. Para desenvolver sem internet, `AUTH_PROVIDER=local`
mantém o login antigo (bcrypt e JWT próprios), mas a API se recusa a subir assim em produção.

### Preparando o Supabase

1. Em **Authentication > Sign In / Providers**, deixe o e-mail ligado e desative
   **Allow new users to sign up**, para que só a API crie contas. Em **Password security**,
   defina o mínimo de 8 caracteres.
2. Em **Project Settings > API Keys**, copie a URL do projeto, a chave publicável
   (`sb_publishable_...`) e a secreta (`sb_secret_...`) para o `backend/.env`, junto com
   `AUTH_PROVIDER=supabase`. A chave secreta nunca vai para o front nem para o repositório.
3. Na pasta `backend`, crie as contas dos usuários que já existem no banco:

   ```powershell
   python -m scripts.migrar_para_supabase
   ```

   Cada um recebe uma senha provisória, mostrada só nessa tela. Use `--sem-troca` para contas de
   demonstração que não devem ser obrigadas a trocar a senha.
4. Rode `backend/scripts/ativar_rls.sql` no **SQL Editor** e faça um login em seguida para
   conferir. Isso fecha a API automática do Supabase para as tabelas do projeto; a nossa API
   não é afetada.

## Publicando no Vercel

O site vira dois projetos no Vercel a partir deste mesmo repositório, um para a API e outro
para o front-end. Publique a API primeiro.

**API** (Root Directory `backend`). Variáveis de ambiente:

- `DATABASE_URL`: string de conexão do Supabase (a mesma do `backend/.env`).
- `AUTH_PROVIDER`: `supabase`.
- `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY` e `SUPABASE_SECRET_KEY`: os mesmos do passo 2 acima.
- `INFERENCE_MODE`: `http` junto com `INFERENCE_URL` para usar o modelo real. O Vercel não roda o
  modelo: `INFERENCE_URL` aponta para o computador que o roda (por exemplo, por um túnel). Com
  o modelo desligado, a captura mostra erro. `mock` devolve classificações simuladas e só serve
  para testar o fluxo.
- `ALLOWED_ORIGINS`: o endereço exato do front publicado, por exemplo
  `https://ecotriall.vercel.app`. Se o Vercel não expuser a variável `VERCEL`, defina também
  `SERVERLESS=1`.

**Front-end** (Root Directory na raiz, preset Vite). Variável de ambiente:

- `VITE_API_URL`: endereço da API publicada, por exemplo `https://ecotriall-api.vercel.app`.

Na API publicada o banco não é criado nem populado no boot, e as fotos vão para uma pasta
temporária, que é apagada entre execuções. `GET /` na API informa `"autenticacao": "supabase"`
quando a configuração está certa.

## Estrutura

- `src/` — front-end (React).
- `backend/` — API (FastAPI) e o contrato de integração com o modelo em `backend/integracao-modelo/`.
