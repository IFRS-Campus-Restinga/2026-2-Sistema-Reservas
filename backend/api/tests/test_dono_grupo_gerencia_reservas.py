"""Testes de visualização de reservas do grupo pelo criador e bloqueio de edição/cancelamento."""

from datetime import time, timedelta
from uuid import uuid4

from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIRequestFactory, force_authenticate

from accounts.enumerations import Papel
from accounts.models import HubUser
from api.enumerations.auditoria_enumerations import AcaoAuditoria
from api.enumerations.status_reserva import StatusReserva
from api.enumerations.tipo_notificacao import TipoNotificacao
from api.enumerations.tipo_recurso_reservavel import TipoRecursoReservavel
from api.models.area_model import Area
from api.models.autorizacao_grupo_model import AutorizacaoGrupo
from api.models.bloco_model import Bloco
from api.models.grupo_model import Grupo
from api.models.log_auditoria_model import LogAuditoria
from api.models.membro_grupo_model import MembroGrupo
from api.models.notificacao_model import Notificacao
from api.models.recorrencia_model import Recorrencia
from api.models.recurso_geral_model import RecursoGeral
from api.models.reserva_area_model import ReservaArea
from api.models.reserva_recurso_geral_model import ReservaRecursoGeral
from api.models.tipo_recurso_model import TipoRecurso
from api.permissions.reserva_permissions import usuario_pode_gerenciar_reserva
from api.views.grupo_view import ReservasGrupoListView
from api.views.recorrencia_view import RecorrenciaReservaAreaDetailView
from api.views.reserva_area_view import ReservaAreaDetailView
from api.views.reserva_recurso_geral_view import ReservaRecursoGeralDetailView


class DonoGrupoVisualizaReservasTests(TestCase):
    def setUp(self):
        self.hoje = timezone.localdate()
        self.dia = self.hoje + timedelta(days=2)

        self.admin = HubUser.objects.create(
            id=uuid4(),
            email="admin@ifrs.edu.br",
            nome="Admin Geral",
            papel=Papel.ADMIN,
            is_staff=True,
            is_active=True,
        )
        self.professor = HubUser.objects.create(
            id=uuid4(),
            email="professor@ifrs.edu.br",
            nome="Prof. Silva",
            papel=Papel.SERVIDOR,
            is_active=True,
        )
        self.outro_professor = HubUser.objects.create(
            id=uuid4(),
            email="outro.prof@ifrs.edu.br",
            nome="Prof. Maria",
            papel=Papel.SERVIDOR,
            is_active=True,
        )
        self.aluno = HubUser.objects.create(
            id=uuid4(),
            email="aluno@aluno.ifrs.edu.br",
            nome="João Aluno",
            papel=Papel.ALUNO,
            is_active=True,
        )

        self.bloco = Bloco.objects.create(nome="Bloco A", numero="1")
        self.area = Area.objects.create(nome="Laboratório 101", bloco=self.bloco, status="ATIVO")
        self.tipo_recurso = TipoRecurso.objects.create(descricao="Projetores")
        self.recurso = RecursoGeral.objects.create(
            nome="Projetor Epson",
            tipo_recurso=self.tipo_recurso,
            tipo_prazo="CURTO",
            quantidade_total=5,
            status="ATIVO",
        )

        # grupo criado pelo professor para alunos, autorizando área e recurso geral
        self.grupo = Grupo.objects.create(
            nome="Projeto Pesquisa",
            tipo_membro_permitido=Papel.ALUNO,
            data_inicio_validade=self.hoje - timedelta(days=5),
            data_fim_validade=self.hoje + timedelta(days=30),
            criador=self.professor,
        )
        AutorizacaoGrupo.objects.create(
            grupo=self.grupo,
            tipo_recurso_autorizado=TipoRecursoReservavel.AREA,
        )
        AutorizacaoGrupo.objects.create(
            grupo=self.grupo,
            tipo_recurso_autorizado=TipoRecursoReservavel.RECURSO_GERAL,
            tipo_recurso=self.tipo_recurso,
        )
        self.membro = MembroGrupo.objects.create(
            grupo=self.grupo,
            usuario=self.aluno,
        )

        self.reserva_area = ReservaArea.objects.create(
            nome="Reserva Estudo",
            descricao="Estudo em grupo",
            status=StatusReserva.CONFIRMADA,
            data=self.dia,
            horario_inicio=time(14, 0),
            horario_fim=time(16, 0),
            tipo_reserva="INTERNA",
            usuario=self.aluno,
            area=self.area,
        )

        self.reserva_recurso = ReservaRecursoGeral.objects.create(
            nome="Reserva Projetor",
            descricao="Apresentação",
            status=StatusReserva.CONFIRMADA,
            data=self.dia,
            horario_inicio=time(10, 0),
            horario_fim=time(12, 0),
            data_devolucao_prevista=self.dia,
            tipo_reserva="INTERNA",
            usuario=self.aluno,
            recurso_geral=self.recurso,
            quantidades=1,
        )

    def test_listar_reservas_do_grupo_somente_leitura(self):
        factory = APIRequestFactory()
        request = factory.get(f"/api/grupos/{self.grupo.pk}/reservas/")
        force_authenticate(request, user=self.professor)
        response = ReservasGrupoListView.as_view()(request, pk=self.grupo.pk)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        nomes = [item["nome"] for item in response.data["results"]]
        self.assertIn("Reserva Estudo", nomes)
        self.assertIn("Reserva Projetor", nomes)

        # outro professor que não é criador do grupo não pode listar
        request_outro = factory.get(f"/api/grupos/{self.grupo.pk}/reservas/")
        force_authenticate(request_outro, user=self.outro_professor)
        response_outro = ReservasGrupoListView.as_view()(request_outro, pk=self.grupo.pk)
        self.assertEqual(response_outro.status_code, status.HTTP_403_FORBIDDEN)

        # garante que usuario_detalhe com nome do aluno vem em todas as modalidades
        for item in response.data["results"]:
            self.assertEqual(item["usuario_detalhe"]["nome"], "João Aluno")

    def test_criador_do_grupo_nao_pode_editar_nem_cancelar_reservas_do_aluno(self):
        self.assertFalse(usuario_pode_gerenciar_reserva(self.professor, self.reserva_area))
        self.assertFalse(usuario_pode_gerenciar_reserva(self.professor, self.reserva_recurso))
        self.assertTrue(usuario_pode_gerenciar_reserva(self.aluno, self.reserva_area))
        self.assertTrue(usuario_pode_gerenciar_reserva(self.admin, self.reserva_area))

        factory = APIRequestFactory()

        # tentativa de editar reserva de área pelo criador do grupo deve falhar com 403
        req_editar = factory.patch(
            f"/api/reservas/areas/{self.reserva_area.pk}/",
            {"nome": "Tentativa Edição"},
            format="json",
        )
        force_authenticate(req_editar, user=self.professor)
        resp_editar = ReservaAreaDetailView.as_view()(req_editar, pk=self.reserva_area.pk)
        self.assertEqual(resp_editar.status_code, status.HTTP_403_FORBIDDEN)

        # tentativa de cancelar reserva de área pelo criador do grupo deve falhar com 403
        req_cancelar_area = factory.patch(
            f"/api/reservas/areas/{self.reserva_area.pk}/",
            {"status": StatusReserva.CANCELADA},
            format="json",
        )
        force_authenticate(req_cancelar_area, user=self.professor)
        resp_cancelar_area = ReservaAreaDetailView.as_view()(req_cancelar_area, pk=self.reserva_area.pk)
        self.assertEqual(resp_cancelar_area.status_code, status.HTTP_403_FORBIDDEN)

        # tentativa de cancelar reserva de recurso geral pelo criador do grupo deve falhar com 403
        req_cancelar_recurso = factory.patch(
            f"/api/reservas/recursos-gerais/{self.reserva_recurso.pk}/",
            {"status": StatusReserva.CANCELADA},
            format="json",
        )
        force_authenticate(req_cancelar_recurso, user=self.professor)
        resp_cancelar_recurso = ReservaRecursoGeralDetailView.as_view()(
            req_cancelar_recurso, pk=self.reserva_recurso.pk
        )
        self.assertEqual(resp_cancelar_recurso.status_code, status.HTTP_403_FORBIDDEN)

        self.reserva_area.refresh_from_db()
        self.reserva_recurso.refresh_from_db()
        self.assertEqual(self.reserva_area.status, StatusReserva.CONFIRMADA)
        self.assertEqual(self.reserva_recurso.status, StatusReserva.CONFIRMADA)

    def test_criador_do_grupo_nao_pode_cancelar_recorrencia_do_aluno(self):
        recorrencia = Recorrencia.objects.create(
            tipo="SEMANAL",
            data_inicio=self.dia,
            data_fim=self.dia + timedelta(days=7),
            usuario=self.aluno,
        )
        ReservaArea.objects.create(
            nome="Série Estudo",
            descricao="Grupo",
            status=StatusReserva.CONFIRMADA,
            data=self.dia,
            horario_inicio=time(8, 0),
            horario_fim=time(10, 0),
            tipo_reserva="INTERNA",
            usuario=self.aluno,
            area=self.area,
            recorrencia=recorrencia,
        )

        factory = APIRequestFactory()
        request = factory.patch(
            f"/api/reservas/areas/recorrencias/{recorrencia.pk}/",
            {"status": StatusReserva.CANCELADA},
            format="json",
        )
        force_authenticate(request, user=self.professor)
        response = RecorrenciaReservaAreaDetailView.as_view()(request, pk=recorrencia.pk)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_edita_e_cancela_reserva_aluno_com_notificacao_e_auditoria(self):
        factory = APIRequestFactory()
        req_editar = factory.patch(
            f"/api/reservas/areas/{self.reserva_area.pk}/",
            {"nome": "Reserva Ajustada pela Admin"},
            format="json",
        )
        force_authenticate(req_editar, user=self.admin)
        resp_editar = ReservaAreaDetailView.as_view()(req_editar, pk=self.reserva_area.pk)
        self.assertEqual(resp_editar.status_code, status.HTTP_200_OK)

        notificacao_alt = Notificacao.objects.filter(
            usuario=self.aluno,
            reserva=self.reserva_area,
            tipo=TipoNotificacao.ALTERACAO_RESERVA,
        ).first()
        self.assertIsNotNone(notificacao_alt)

        req_cancelar = factory.patch(
            f"/api/reservas/areas/{self.reserva_area.pk}/",
            {"status": StatusReserva.CANCELADA},
            format="json",
        )
        force_authenticate(req_cancelar, user=self.admin)
        resp_cancelar = ReservaAreaDetailView.as_view()(req_cancelar, pk=self.reserva_area.pk)
        self.assertEqual(resp_cancelar.status_code, status.HTTP_200_OK)

        self.reserva_area.refresh_from_db()
        self.assertEqual(self.reserva_area.status, StatusReserva.CANCELADA)
        self.assertEqual(self.reserva_area.cancelada_por, self.admin)
        self.assertIsNotNone(self.reserva_area.cancelada_em)

        log = LogAuditoria.objects.filter(
            responsavel=self.admin,
            acao=AcaoAuditoria.CANCELAR,
            objeto_id=self.reserva_area.pk,
        ).first()
        self.assertIsNotNone(log)
