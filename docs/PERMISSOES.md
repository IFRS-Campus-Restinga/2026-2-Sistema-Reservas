# Permissões: como usar nas suas telas e APIs

**Regra de ouro:** quem decide é o **backend**. O front só usa as permissões para mostrar ou esconder botões e telas. Toda API precisa validar por conta própria.

## Quem pode o quê

| Papel | Reservar | Criar grupos |
|---|---|---|
| **Admin** | Tudo, sem precisar de grupo | De alunos e de servidores |
| **Servidor** | Tudo, **exceto veículo**. Veículo só se estiver em um grupo vigente | Só de alunos |
| **Aluno** | Só o que um grupo vigente autorizar | Não cria |

Um grupo é "vigente" quando está dentro da validade dele e da validade do membro.

Servidor, aluno e convidado vêm do perfil de acesso do HUB. O admin **não** vem do HUB: é quem tem o e-mail cadastrado em Administradores autorizados, preenchido pelo comando `python manage.py inicializar_admins` a partir de `backend/scripts/administradores.json`. O papel é recalculado sempre que o usuário é sincronizado com o HUB (no login e na renovação da sessão).

Todas as regras ficam em `backend/api/permissions/`.

## Backend

Aqui entram duas classes diferentes, e é importante não misturar:

| | O que é | Herda de | Onde fica |
|---|---|---|---|
| **View** | O endpoint (o `get`, o `post`...) | `APIView`, como sempre | `api/views/` |
| **Permissão** | A regra que diz *quem* pode | `UsuarioAutenticado` | `api/permissions/` |

A view **não** herda de `UsuarioAutenticado`. Ela só **informa** qual permissão usar, no atributo `permission_classes`.

### 1. Criando uma view: escolha uma permissão que já existe

```python
from rest_framework.views import APIView
from api.permissions.escrita_admin import EscritaAdmin


class VeiculoListCreateView(APIView):
    permission_classes = [EscritaAdmin]

    def get(self, request):
        ...  # qualquer usuário logado consegue

    def post(self, request):
        ...  # só admin consegue; os outros recebem 403
```

A view não precisa checar login nem papel. A permissão faz isso antes do `get`/`post` rodar.

Permissões que já existem:

| Permissão | Quem passa |
|---|---|
| `EscritaAdmin` | Leitura: qualquer usuário logado. Escrita: só admin. Use nos cadastros (veículos, áreas, recursos...) |
| `SomenteAdministrador` | Leitura e escrita: só admin. Use em APIs administrativas restritas, como solicitações e análise de termos |
| `PodeCriarGrupo` | Leitura: qualquer usuário logado. Criar: admin e servidor, conforme o tipo do grupo |
| `PodeGerenciarGrupo` | O criador do grupo ou admin |
| `PodeGerenciarMembrosGrupo` | O criador do grupo ou admin |
| `PodeGerenciarReserva` | O responsável pela reserva ou admin |
| `LeituraPublica` | Leitura: qualquer pessoa, **mesmo sem login**. Escrita: ninguém. Use só combinada com outra regra (veja abaixo) |

#### Endpoints públicos (sem login)

Alguns dados precisam ser lidos por visitantes, como os usados pelo calendário público (`/api/areas/`, `/api/blocos/`, `/api/data-atual/` e a listagem de `/api/reservas/areas/`). Nesses casos, combine `LeituraPublica` com a regra de escrita usando `|` e troque a autenticação pela opcional:

```python
from api.permissions.escrita_admin import EscritaAdmin
from api.permissions.regras_comuns import LeituraPublica
from hub_integrations.authentication import HubJWTAuthenticationOpcional


class AreaListCreateView(APIView):
    authentication_classes = [HubJWTAuthenticationOpcional]
    permission_classes = [LeituraPublica | EscritaAdmin]  # GET: todos. POST: só admin
```

- `HubJWTAuthenticationOpcional` trata token inválido ou expirado como visitante. Sem ela, quem tem um cookie vencido recebe 401 até nas leituras públicas.
- Tudo o que o serializer devolve fica visível para qualquer pessoa. Não exponha dados pessoais além do necessário.

> ⚠️ **Nunca deixe uma view sem `permission_classes`.** Sem esse atributo, qualquer usuário logado consegue criar, editar e excluir.

### 2. Nenhuma serve? Crie uma permissão e use na view

**Passo 1:** crie a permissão em `api/permissions/`, herdando de `UsuarioAutenticado`, e escreva a regra em `tem_permissao`:

```python
# api/permissions/reserva_permissions.py
from api.permissions.regras_comuns import UsuarioAutenticado, usuario_e_admin


class PodeAprovarReserva(UsuarioAutenticado):
    message = "Apenas administradores podem aprovar reservas."

    def tem_permissao(self, request, view):
        return usuario_e_admin(request.user)
```

- O `UsuarioAutenticado` barra quem não está logado (a API responde 401) **antes** de chamar `tem_permissao`. Então ali o usuário sempre está logado, e você não precisa checar isso.
- Retornou `True`, a pessoa passa. Retornou `False`, a API responde 403 com a `message`.

**Passo 2:** use a permissão na view, igual ao passo 1:

```python
from rest_framework.views import APIView
from api.permissions.reserva_permissions import PodeAprovarReserva


class AprovarReservaView(APIView):
    permission_classes = [PodeAprovarReserva]

    def post(self, request, pk):
        ...
```

Para saber se alguém é admin, use **sempre** `usuario_e_admin(user)`. Não compare `user.papel == 'admin'`, porque isso ignora o `is_staff`.

> A regra depende do registro (ex.: "só o dono da reserva pode editar")? Veja `PodeGerenciarReserva`, em `reserva_permissions.py`, e como a `ReservaRecursoGeralDetailView` a usa.

### 3. Reservas: chame `pode_reservar` ao criar e ao editar

```python
from rest_framework.exceptions import PermissionDenied
from api.enumerations.tipo_recurso_reservavel import TipoRecursoReservavel
from api.permissions.regras_reserva import pode_reservar

if not pode_reservar(request.user, TipoRecursoReservavel.RECURSO_GERAL, recurso.tipo_recurso_id, data, data_devolucao):
    raise PermissionDenied("Você não tem autorização para reservar este recurso nesse período.")
```

| Reserva de | Tipo | `tipo_recurso_id` |
|---|---|---|
| Recurso geral | `TipoRecursoReservavel.RECURSO_GERAL` | `recurso.tipo_recurso_id` |
| Veículo | `TipoRecursoReservavel.VEICULO` | não precisa |
| Área | `TipoRecursoReservavel.AREA` | não precisa |

- Passe em `data` o **dia da retirada** e em `data_fim` o **dia da devolução**. A autorização precisa valer no período da reserva, não só hoje. Em reservas de um dia só, basta a `data`.
- **Ao editar**, confira a autorização do **dono da reserva** (`reserva.usuario`), não de quem está editando. Um admin pode editar a reserva de um aluno, mas o que importa é se o aluno pode reservar aquilo.
- Exemplo pronto: `validar_autorizacao` em `api/validators/reserva_recurso_geral_validator.py`.

Quando a reserva depende de grupo, `pode_reservar` exige cobertura contínua de grupo/vínculo em todos os dias do período, incluindo retirada e devolução. Grupos consecutivos ou sobrepostos podem se complementar, mas nenhum dia pode ficar sem autorização. Só contam grupos compatíveis com o papel do usuário e a categoria reservada; para recursos gerais, também deve coincidir o `tipo_recurso_id`. A cobertura termina na primeira expiração entre grupo e vínculo do membro. Grupos e membros excluídos não autorizam reservas. Alunos que já tiveram reservas, mas não possuem mais grupo vigente para a modalidade/tipo de recurso, continuam visualizando o histórico em Minhas Reservas, porém não podem editar nem cancelar reservas ou recorrências (`validar_autorizacao_cancelamento` em `reserva_permissions.py`).

Para veículos, somente administradores e servidores autorizados podem reservar; alunos não recebem essa autorização, inclusive por configurações antigas. Na edição, revalide o dono. No cancelamento, use `validar_cancelamento` de `services/reserva_veiculo_service.py`, que não exige autorização de grupo vigente. Veja [as regras de veículos](RESERVAS_VEICULOS.md).

### 4. Grupos e membros têm exclusão lógica

Excluir um grupo ou remover um membro **não apaga** o registro: só preenche `excluido_em`. Excluir um grupo marca também todos os seus membros. Readicionar um membro removido cria um registro novo; o antigo fica como histórico.

| Para | Use | Traz |
|---|---|---|
| Regras, permissões, telas | `Grupo.objects` / `MembroGrupo.objects` | Só os ativos |
| Histórico, auditoria | `Grupo.todos` / `MembroGrupo.todos` | Tudo, inclusive excluídos |

- Para checar se alguém tem autorização, use `pode_reservar` ou `autorizacoes_vigentes`. Elas já ignoram os excluídos.
- Filtros que atravessam a relação pelo outro lado **não** ignoram os excluídos. Ex.: `HubUser.objects.filter(autorizacoes_grupo__grupo=grupo)` traz também quem já foi removido. Nesses casos, parta do `MembroGrupo.objects`:

```python
usuarios_do_grupo = MembroGrupo.objects.filter(grupo=grupo).values('usuario_id')
```

## Frontend

O `/session/me/` já traz as permissões calculadas. O `MainLayout` carrega o usuário uma vez e o disponibiliza para qualquer componente (páginas, sidebar, modais) pelo `UsuarioContext`:

```jsx
import { useUsuario } from '../../hooks/useUsuario';

const usuario = useUsuario();
```

```json
{
  "papel": "servidor",
  "permissoes": {
    "administrador": false,
    "criar_grupos_de": ["aluno"],
    "reservar_sem_grupo": ["AREA", "RECURSO_GERAL"]
  },
  "autorizacoes": [
    { "grupo": 12, "grupo_nome": "...", "tipo_recurso_autorizado": "VEICULO", "tipo_recurso": null, "valido_ate": "2026-12-31" }
  ]
}
```

- Use as funções de `src/utils/permissoes.js`: `ehAdministrador`, `podeCriarGrupo`, `podeGerenciarGrupos`, `podeReservar(usuario, tipo)`, `podeReservarModalidade(usuario, modalidade, tipoRecursoId)`, `podeReservarArea`, `podeReservarVeiculo`, `podeReservarRecursoGeral`, `podeReservarAlgo`, `podeVerMinhasReservas`. Os tipos ficam em `src/utils/tipoRecursoReservavel.js`.
- **Não** faça `usuario.papel === 'admin'` nas telas. Se a regra mudar no backend, o front acompanha sozinho.
- Esconder um botão não protege nada. Trate o erro **403** da API e mostre a mensagem que vier nele.

### Telas e tabs do menu: declare a permissão em `src/config/rotas.js`

Cada tela é uma entrada em `ROTAS`. A mesma entrada gera a rota, a tab da sidebar e a proteção:

```js
{
  id: "veiculos",
  path: "/veiculos",
  componente: Veiculos,
  permissao: podeReservarVeiculo,
  menu: { titulo: "Veículos", icone: Car },
},
```

- `permissao`: a função que decide quem acessa. Sem ela, qualquer usuário logado acessa.
- `menu`: só nas telas que aparecem na sidebar. Telas de detalhe (`/veiculos/:id`) não têm `menu`, mas **precisam** repetir a `permissao` da tela principal.
- `publica: true`: a tela abre mesmo sem login (hoje, só o Calendário). Nas demais, o visitante vê a tela "Não autenticado".
- Quem não tem permissão não vê a tab e, se digitar a URL, é redirecionado para a página inicial (`rotaInicial` em `src/config/rotas.js`, usada por `src/routes/RotaProtegida.jsx`): a Home para quem pode reservar algo, o Calendário para os demais.

Não adicione rotas direto no `AppRoutes.jsx`: ele só percorre o `ROTAS`.

### Botões e ações dentro da tela

```jsx
import { usePermissao } from '../../hooks/usePermissao';
import { podeGerenciarGrupos } from '../../utils/permissoes';

const podeCriar = usePermissao(podeGerenciarGrupos);
```

Se o código estiver depois de um `return` antecipado (ex.: `if (carregando) return ...`), hooks não podem ser chamados ali. Nesse caso, chame a função direto: `podeGerenciarGrupos(usuario)`.

## Precisa mudar uma regra?

| Regra | Onde mudar |
|---|---|
| O que cada papel reserva sem grupo | `TIPOS_RESERVA_LIVRE_POR_PAPEL` em `regras_reserva.py` |
| Quem cria qual tipo de grupo | `PAPEIS_QUE_PODEM_CRIAR_POR_TIPO_MEMBRO` em `grupo_permissions.py` |
| Quem vê cada tela/tab no front | `permissao` da rota em `src/config/rotas.js` |

Mude só ali. O `/me`, as permissões e a validação dos grupos já usam esses valores.

Telas e tabs hoje:

| Tela | Quem vê |
|---|---|
| Calendário | Qualquer pessoa, mesmo sem login. É a página inicial de quem não pode reservar nada |
| Home | Quem pode reservar ao menos um tipo (`podeReservarAlgo`) |
| Minhas Reservas, Notificações | Quem pode reservar ao menos um tipo ou já possui histórico de reservas (`podeVerMinhasReservas`) |
| Áreas, Recursos, Veículos | Quem pode reservar aquele tipo (sem grupo ou por grupo vigente) |
| Meus Grupos | Quem pode criar grupos (admin e servidor) |
| Administração | Só admin |

## Checklist antes do PR

- [ ] Toda view nova tem `permission_classes` com uma permissão que herda de `UsuarioAutenticado` (ou `LeituraPublica | ...`, se a leitura for pública)
- [ ] Criação e edição de reserva chamam `pode_reservar`
- [ ] Consultas de grupos e membros partem de `objects` (ativos), nunca de um filtro pelo lado do usuário
- [ ] Nenhuma comparação `papel == 'admin'`, nem no back nem no front
- [ ] Toda tela nova está em `src/config/rotas.js` com a `permissao` certa (inclusive as de detalhe)
