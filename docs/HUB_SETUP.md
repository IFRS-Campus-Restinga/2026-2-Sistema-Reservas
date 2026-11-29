# Setup local — integração com o HUB

Guia pra rodar o backend do Reserva de Recursos localmente já autenticando via HUB. Não cobre a lógica/arquitetura da integração (isso está no código, em `backend/accounts` e `backend/hub_integrations`), só os passos pra deixar o ambiente funcionando.

## 1. Suba o HUB localmente primeiro

O Reserva de Recursos depende do HUB rodando (é ele quem cuida do login). Siga o setup do repositório `sistemas` (branch `staging`), via Dev Containers do VS Code,  backend em `http://localhost:8000`, front em `http://localhost:3000`.

### Credencial do Google OAuth (necessária pra logar no HUB)

O login do HUB é só via Google, cada pessoa rodando o HUB localmente precisa da própria credencial (o Client ID de produção só libera o domínio real, não `localhost`):

1. Copie `sistemas/backend/.env.example` para `sistemas/backend/.env`, e `sistemas/frontend/.env.example` para `sistemas/frontend/.env`
2. Acesse [console.cloud.google.com](https://console.cloud.google.com) → **APIs e Serviços → Credenciais**.
3. **Criar credenciais → ID do cliente OAuth** → tipo **Aplicativo da Web**.
4. Em **Origens JavaScript autorizadas**, adicione:
   - `http://localhost:3000` (HUB rodando via Dev Containers)
   - `http://localhost:5173` (se algum dia rodar o front do HUB com `npm run dev` em vez de Dev Containers)
5. Em **URIs de redirecionamento autorizados**, adicione:
   - `http://localhost:8000/django-admin/google-callback/`
6. Copie o **Client ID** gerado (formato `algo.apps.googleusercontent.com`) — não precisa do Client Secret pro login normal.
7. Cole esse Client ID em **dois lugares** do HUB: `sistemas/backend/.env` (`GOOGLE_OAUTH2_CLIENT_ID`) e `sistemas/frontend/.env` (`VITE_GOOGLE_OAUTH2_CLIENT_ID`).

Confirme que subiu antes de continuar: acesse `http://localhost:3000` e logue com sua conta Google.

## 2. Instale as dependências do backend

```powershell
cd backend
pip install -r requirements.txt
```

## 3. Configure o `.env`

Copie `backend/.env.example` pra `backend/.env` e preencha:

### `SECRET_KEY`

Essa é a chave que assina/valida o JWT, **precisa ser exatamente igual nos dois lados** (`.env` do HUB e `.env` do Reserva de Recursos). Não é uma chave que cada sistema gera a sua; é uma única chave, compartilhada, copiada nos dois arquivos.

Passo a passo:

1. O `.env.example` do HUB só traz um texto de exemplo tipo `your-secret-key-here-change-in-production`, não uma chave de verdade → você precisa gerar uma chave nova e colocar **nos dois `.env`** (HUB e Reserva de Recursos, o mesmo valor nos dois).

2. **Como gerar uma chave nova.** Duas opções, tanto faz qual:

   **Opção A: deixar o Django gerar uma aleatória de verdade** (recomendado, já sai no formato que o Django espera):
   ```powershell
   python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
   ```
   Isso imprime uma string tipo `k9x!2mz8...`. Copie ela inteira.

   **Opção B: digitar algo aleatório na mão**, se não quiser rodar comando nenhum: qualquer string longa, misturando letras, números e símbolos, serve. Não existe validação de formato pois em dev local não tem tanto risco.

3. **Cole o mesmo valor gerado (Opção A ou B) em `SECRET_KEY` nos dois arquivos**: `sistemas/backend/.env` e `backend/.env` (deste projeto).

### Resto das variáveis

- **`AUTH_COOKIE_NAME`, `REFRESH_COOKIE_NAME`, `AUTH_COOKIE_HTTPONLY`, `AUTH_COOKIE_SECURE`, `AUTH_COOKIE_SAMESITE`**, mesmos valores do `.env` do HUB (os defaults do `.env.example` já batem com o padrão do HUB, normalmente não precisa mudar nada aqui).
- **`HUB_BASE_URL`**: `http://localhost:8000` em dev local.
- **`HUB_SYSTEM_API_KEY`**: só se consegue depois do passo 4 (mais abaixo).

## 4. Cadastre o Reserva de Recursos no seu HUB local

Cada pessoa que rodar o HUB localmente precisa cadastrar o sistema de novo (o `api_key` não é compartilhado entre ambientes).

1. Logado como admin no front do HUB (`localhost:3000`), abra o menu **Sistemas** → **+**.
2. Preencha: Nome = `Reserva de Recursos`, URL do sistema = `http://localhost:8001`, Secret Key = qualquer valor, Estado atual = `Em desenvolvimento`, Ativo.
3. **Equipe de desenvolvimento**: exige pelo menos 1 usuário com perfil `aluno`. Se não tiver nenhum, crie um rapidinho pelo shell do HUB:
   ```powershell
   docker exec -it hub-sistemas-ifrs-backend-1 python manage.py shell -c "
   from hub_users.services.user_service import UserService
   u, _ = UserService.create_user({'email': 'aluno.teste@example.com', 'first_name': 'Aluno', 'last_name': 'Teste', 'access_profile': 'aluno'})
   u.is_active = True; u.save()
   "
   ```
4. Depois de cadastrar, clique nos "..." do card do sistema criado e selecione "detalhes", ele mostra **ID do sistema** e **Chave de API do sistema**. Copie a Chave de API pra `HUB_SYSTEM_API_KEY` no `.env` do Reserva de Recursos.

## 5. Rode as migrations e suba o servidor

```powershell
python manage.py migrate
python manage.py inicializar_admins
python manage.py runserver 8001
```

O `inicializar_admins` autoriza como admin os e-mails de `backend/scripts/administradores.json` (ex.: `[{"email": "fulano@restinga.ifrs.edu.br", "setor": "Infraestrutura"}]`). O setor é opcional: sem ele, a pessoa é admin geral. Quem tiver `"master": true` é o admin master, sempre geral, e é o único que pode tornar alguém admin, mudar o setor ou remover o papel pela aba Usuários. Quem estiver na lista já entra como admin no primeiro acesso; os grupos do HUB não definem mais quem é admin.

Acesse sempre como **`http://localhost:8001`**, nunca `127.0.0.1:8001` — os cookies do HUB são host-only e ficam presos ao host exato usado no login (`localhost`). Usar `127.0.0.1` faz o navegador não mandar o cookie, e a autenticação parece simplesmente não funcionar.

## 6. Teste o fluxo completo

1. Já logado no HUB (`localhost:3000`), vá em **Sistemas** e clique no card do **Reserva de Recursos**.
## Modo demonstração (sem HUB)

Para apresentar o sistema sem subir o HUB, ligue no `.env`:

```
MODO_DEMONSTRACAO=True
```

Rode `python manage.py popular_banco` para criar os usuários de demonstração (Helena Duarte, admin; Paulo Rezende, servidor; Clara Nogueira, aluna; Marcos Visitante, convidado), com grupos e reservas na semana atual.

Com o modo ligado, quem acessa sem sessão do HUB já entra logado como a Helena (admin): o backend assina um token igual ao do HUB e grava no cookie `access_token`, e o sistema funciona normalmente. Para trocar de perfil, clique no próprio nome no topo e use o menu **Visualizar como**.

- Nunca ligue em produção: qualquer pessoa entraria como admin.
- Ao desligar o modo, quem estava logado com um usuário de demonstração é deslogado na próxima requisição e vê a tela de não autenticado.
- Como o cookie `access_token` é do host `localhost`, entrar em modo demonstração substitui a sessão do HUB local. Para voltar ao HUB, desligue o modo e faça login nele de novo.
