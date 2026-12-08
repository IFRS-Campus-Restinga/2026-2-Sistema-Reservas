# 2026-2-Sistema-Reservas

## Pré-requisitos

O login depende do HUB rodando localmente (via Docker/Dev Containers). Setup completo (variáveis de ambiente, credencial do Google, cadastro do sistema no HUB): [docs/HUB_SETUP.md](docs/HUB_SETUP.md).

Ao criar APIs ou telas, siga o guia de permissões: [docs/PERMISSOES.md](docs/PERMISSOES.md).

Ao criar views que alteram dados, siga o guia de auditoria: [docs/AUDITORIA.md](docs/AUDITORIA.md).

## Rodando o backend

```powershell
cd backend
python manage.py migrate
python manage.py inicializar_admins
python manage.py runserver 8001
```

Acesse sempre como `http://localhost:8001`, nunca `127.0.0.1:8001`, os cookies do HUB são host-only e ficam presos ao host usado no login.

## Rodando o frontend

Tem dois jeitos de rodar o front, dependendo do que você está fazendo.

### Desenvolvimento (código no front)

```powershell
cd frontend
npm install
npm run dev
```

Acesse `http://localhost:5173`. O Vite atualiza a tela sozinho a cada mudança de código, sem precisar buildar nada. Chamadas de API (`/session/...`, `/api/...`) são encaminhadas automaticamente pro backend (`localhost:8001`), configurado em `vite.config.js` (`server.proxy`).

Pra logar: como o cookie do HUB é preso a `localhost` (não à porta), basta ter feito login uma vez pelo fluxo normal (HUB → clica no card do Reserva de Recursos, que abre em `:8001`), o mesmo cookie já vale pra `:5173`.

### Como vai rodar de verdade (backend servindo o React já buildado)

```powershell
cd frontend
npm run build
```

Isso gera os arquivos finais em `backend/frontend/` (não em `frontend/dist/`, é uma pasta de saída customizada — ver `vite.config.js`). Com o backend rodando, acesse `http://localhost:8001/` direto: o Django serve o `index.html` buildado.

Use esse modo pra validar que tudo funciona numa origem só, do jeito que vai rodar em produção, não pra codar no dia a dia (precisaria rodar `npm run build` de novo a cada mudança).

## Sincronização automática do timetable

A sincronização roda diariamente às **6h, no horário de Brasília**. Para mudar a hora, altere `HORARIO_SINCRONIZACAO` em `backend/api/services/timetable/controle_service.py`. Configure a grade e o período em `backend/.env` e ative a rotina em **Administração → Timetable**.

### Desenvolvimento local

Em um segundo terminal, a partir da raiz do projeto e com o mesmo ambiente Python do backend, execute:

```powershell
cd backend
python manage.py agendar_timetable
```

Deixe o terminal aberto. O comando verifica a agenda a cada 30 segundos.

### Agendamento fora do desenvolvimento

Em produção, agende `python manage.py agendar_timetable --uma-vez` a cada minuto, usando o ambiente Python e o banco do backend.

#### Linux e macOS com crontab

No servidor, use `crontab -e` na conta que executará a tarefa e adicione uma entrada como esta, substituindo os caminhos pelos do deploy:

```cron
* * * * * cd /caminho/do/projeto/backend && /caminho/da/venv/bin/python manage.py agendar_timetable --uma-vez
```

No macOS, também é possível usar `launchd`.

#### Windows com o Agendador de Tarefas

Configure uma tarefa para repetir a cada minuto e executar `manage.py agendar_timetable --uma-vez` com o Python do ambiente virtual e a pasta `backend` como diretório de trabalho.

#### Contêineres e plataformas de hospedagem

Agende o comando acima a cada minuto ou mantenha `python manage.py agendar_timetable` como serviço em segundo plano. O processo precisa acessar o banco do backend.
