"""Testes de acesso ao histórico em Minhas Reservas e bloqueio de cancelamento sem grupo vigente."""

from datetime import time, timedelta
from uuid import uuid4

from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIRequestFactory, force_authenticate

from accounts.enumerations import Papel
from accounts.models import HubUser
from api.enumerations.status_reserva import StatusReserva
from api.enumerations.tipo_recurso_reservavel import TipoRecursoReservavel
from api.models import (
    AutorizacaoGrupo,
    Grupo,
    MembroGrupo,
    Recorrencia,
    RecursoGeral,
    ReservaArea,
    ReservaRecursoGeral,
    TipoRecurso,
)
from api.views.minhas_reservas_view import MinhasReservasListView
from api.views.recorrencia_view import RecorrenciaReservaAreaDetailView
from api.views.reserva_area_view import ReservaAreaDetailView
from api.views.reserva_recurso_geral_view import ReservaRecursoGeralDetailView
from hub_integrations.views.me import quem_sou_eu
from .base_revisao import BaseRevisaoTests


class MinhasReservasHistoricoTests(BaseRevisaoTests):
    def setUp(self):
        super().setUp()
        self.hoje = timezone.localdate()
        self.aluno = HubUser.objects.create(
            id=uuid4(),
            email='aluno.historico@example.test',
            nome='Aluno Histórico',
            papel=Papel.ALUNO,
            is_active=True,
        )

    def _me(self, usuario):
        request = APIRequestFactory().get('/session/me/')
        force_authenticate(request, user=usuario)
        return quem_sou_eu(request)

    def _minhas_reservas(self, usuario):
        request = APIRequestFactory().get('/api/reservas/minhas/')
        force_authenticate(request, user=usuario)
        return MinhasReservasListView.as_view()(request)

    def _criar_reserva_aluno(self, nome='Reserva Antiga'):
        dados = self.dados()
        dados['usuario'] = self.aluno
        dados['nome'] = nome
        dados['status'] = StatusReserva.CONFIRMADA
        return ReservaArea.objects.create(area=self.area, **dados)

    def test_aluno_sem_grupo_e_sem_reservas_nao_possui_reservas(self):
        resposta = self._me(self.aluno)
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.data['autorizacoes'], [])
        self.assertFalse(resposta.data['permissoes']['possui_reservas'])

    def test_aluno_com_grupo_expirado_mas_com_reserva_mantem_possui_reservas(self):
        grupo = Grupo.objects.create(
            nome='Grupo Expirado',
            tipo_membro_permitido=Papel.ALUNO,
            data_inicio_validade=self.hoje - timedelta(days=30),
            data_fim_validade=self.hoje - timedelta(days=1),
            criador=self.usuario,
        )
        AutorizacaoGrupo.objects.create(
            grupo=grupo,
            tipo_recurso_autorizado=TipoRecursoReservavel.AREA,
        )
        MembroGrupo.objects.create(grupo=grupo, usuario=self.aluno)
        self._criar_reserva_aluno()

        resposta_me = self._me(self.aluno)
        self.assertEqual(resposta_me.status_code, 200)
        self.assertEqual(resposta_me.data['autorizacoes'], [])
        self.assertTrue(resposta_me.data['permissoes']['possui_reservas'])

        resposta_reservas = self._minhas_reservas(self.aluno)
        self.assertEqual(resposta_reservas.status_code, 200)
        self.assertEqual(resposta_reservas.data['count'], 1)
        self.assertEqual(resposta_reservas.data['results'][0]['nome'], 'Reserva Antiga')

    def test_aluno_removido_de_grupo_mas_com_reserva_mantem_acesso_ao_historico(self):
        grupo = Grupo.objects.create(
            nome='Grupo Vigente',
            tipo_membro_permitido=Papel.ALUNO,
            data_inicio_validade=self.hoje - timedelta(days=5),
            data_fim_validade=self.hoje + timedelta(days=10),
            criador=self.usuario,
        )
        AutorizacaoGrupo.objects.create(
            grupo=grupo,
            tipo_recurso_autorizado=TipoRecursoReservavel.AREA,
        )
        membro = MembroGrupo.objects.create(grupo=grupo, usuario=self.aluno)
        self._criar_reserva_aluno('Reserva Antes da Saída')
        membro.delete()

        resposta_me = self._me(self.aluno)
        self.assertEqual(resposta_me.data['autorizacoes'], [])
        self.assertTrue(resposta_me.data['permissoes']['possui_reservas'])

        resposta_reservas = self._minhas_reservas(self.aluno)
        self.assertEqual(resposta_reservas.status_code, 200)
        self.assertEqual(resposta_reservas.data['count'], 1)

    def test_aluno_sem_grupo_vigente_nao_pode_cancelar_reserva_nem_recorrencia(self):
        tipo_recurso = TipoRecurso.objects.create(descricao='Notebooks')
        recurso = RecursoGeral.objects.create(
            nome='Notebook 01',
            tipo_recurso=tipo_recurso,
            tipo_prazo='CURTO',
            quantidade_total=2,
            status='ATIVO',
        )
        grupo = Grupo.objects.create(
            nome='Grupo Temporário',
            tipo_membro_permitido=Papel.ALUNO,
            data_inicio_validade=self.hoje - timedelta(days=10),
            data_fim_validade=self.hoje + timedelta(days=15),
            criador=self.usuario,
        )
        AutorizacaoGrupo.objects.create(
            grupo=grupo,
            tipo_recurso_autorizado=TipoRecursoReservavel.AREA,
        )
        AutorizacaoGrupo.objects.create(
            grupo=grupo,
            tipo_recurso_autorizado=TipoRecursoReservavel.RECURSO_GERAL,
            tipo_recurso=tipo_recurso,
        )
        membro = MembroGrupo.objects.create(grupo=grupo, usuario=self.aluno)

        reserva_area = self._criar_reserva_aluno('Reserva Área Futura')
        reserva_recurso = ReservaRecursoGeral.objects.create(
            nome='Reserva Notebook',
            descricao='Uso em laboratório',
            status=StatusReserva.CONFIRMADA,
            data=self.hoje + timedelta(days=3),
            data_devolucao_prevista=self.hoje + timedelta(days=3),
            horario_inicio=time(9, 0),
            horario_fim=time(11, 0),
            tipo_reserva='INTERNA',
            usuario=self.aluno,
            recurso_geral=recurso,
            quantidades=1,
        )
        recorrencia = Recorrencia.objects.create(
            tipo='SEMANAL',
            data_inicio=self.hoje + timedelta(days=2),
            data_fim=self.hoje + timedelta(days=9),
            usuario=self.aluno,
        )
        ReservaArea.objects.create(
            nome='Série Área',
            descricao='Série',
            status=StatusReserva.CONFIRMADA,
            data=self.hoje + timedelta(days=2),
            horario_inicio=time(14, 0),
            horario_fim=time(16, 0),
            tipo_reserva='INTERNA',
            usuario=self.aluno,
            area=self.area,
            recorrencia=recorrencia,
        )

        # após encerrar a vigência do vínculo, o aluno perde o direito de cancelar
        membro.data_fim_validade = self.hoje - timedelta(days=1)
        membro.save()

        factory = APIRequestFactory()

        req_area = factory.patch(
            f'/api/reservas/areas/{reserva_area.pk}/',
            {'status': StatusReserva.CANCELADA},
            format='json',
        )
        force_authenticate(req_area, user=self.aluno)
        resp_area = ReservaAreaDetailView.as_view()(req_area, pk=reserva_area.pk)
        self.assertEqual(resp_area.status_code, status.HTTP_403_FORBIDDEN)

        req_recurso = factory.patch(
            f'/api/reservas/recursos-gerais/{reserva_recurso.pk}/',
            {'status': StatusReserva.CANCELADA},
            format='json',
        )
        force_authenticate(req_recurso, user=self.aluno)
        resp_recurso = ReservaRecursoGeralDetailView.as_view()(req_recurso, pk=reserva_recurso.pk)
        self.assertEqual(resp_recurso.status_code, status.HTTP_403_FORBIDDEN)

        req_rec = factory.patch(
            f'/api/reservas/areas/recorrencias/{recorrencia.pk}/',
            {'status': StatusReserva.CANCELADA},
            format='json',
        )
        force_authenticate(req_rec, user=self.aluno)
        resp_rec = RecorrenciaReservaAreaDetailView.as_view()(req_rec, pk=recorrencia.pk)
        self.assertEqual(resp_rec.status_code, status.HTTP_403_FORBIDDEN)

        reserva_area.refresh_from_db()
        reserva_recurso.refresh_from_db()
        self.assertEqual(reserva_area.status, StatusReserva.CONFIRMADA)
        self.assertEqual(reserva_recurso.status, StatusReserva.CONFIRMADA)

    def test_aluno_com_grupo_vigente_pode_cancelar_propria_reserva(self):
        grupo = Grupo.objects.create(
            nome='Grupo Ativo',
            tipo_membro_permitido=Papel.ALUNO,
            data_inicio_validade=self.hoje - timedelta(days=5),
            data_fim_validade=self.hoje + timedelta(days=15),
            criador=self.usuario,
        )
        AutorizacaoGrupo.objects.create(
            grupo=grupo,
            tipo_recurso_autorizado=TipoRecursoReservavel.AREA,
        )
        MembroGrupo.objects.create(grupo=grupo, usuario=self.aluno)
        reserva_area = self._criar_reserva_aluno('Reserva Cancelável')

        factory = APIRequestFactory()
        req = factory.patch(
            f'/api/reservas/areas/{reserva_area.pk}/',
            {'status': StatusReserva.CANCELADA},
            format='json',
        )
        force_authenticate(req, user=self.aluno)
        resp = ReservaAreaDetailView.as_view()(req, pk=reserva_area.pk)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

        reserva_area.refresh_from_db()
        self.assertEqual(reserva_area.status, StatusReserva.CANCELADA)
