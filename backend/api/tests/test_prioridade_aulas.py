from datetime import date, time, timedelta
from uuid import uuid4

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIRequestFactory, force_authenticate

from accounts.enumerations import Papel
from accounts.models import HubUser
from api.enumerations import StatusReserva
from api.enumerations.timetable_enumerations.dia_semana_enum import DiaSemana
from api.models.area_model import Area
from api.models.bloco_model import Bloco
from api.models.notificacao_model import Notificacao
from api.models.reserva_area_model import ReservaArea
from api.models.timetable import CelulaTimetable, HorarioTimetable, PeriodoLetivo
from api.services.timetable.reservas_timetable_service import ReservasTimetableService
from api.views.opcoes_disponibilidade_view import OpcoesDisponibilidadeView
from api.views.reserva_area_view import ReservaAreaListCreateView

DIAS_SEMANA_MAPA = {
    0: DiaSemana.SEGUNDA,
    1: DiaSemana.TERCA,
    2: DiaSemana.QUARTA,
    3: DiaSemana.QUINTA,
    4: DiaSemana.SEXTA,
    5: DiaSemana.SABADO,
    6: DiaSemana.DOMINGO,
}


class PrioridadeAulasTests(TestCase):
    def setUp(self):
        self.servidor = HubUser.objects.create(
            id=uuid4(),
            email='servidor.aula@example.test',
            nome='Servidor Teste',
            papel=Papel.SERVIDOR,
            is_active=True,
        )
        self.outro_servidor = HubUser.objects.create(
            id=uuid4(),
            email='outro.servidor@example.test',
            nome='Outro Servidor',
            papel=Papel.SERVIDOR,
            is_active=True,
        )
        self.aluno = HubUser.objects.create(
            id=uuid4(),
            email='aluno.teste@example.test',
            nome='Aluno Teste',
            papel=Papel.ALUNO,
            is_active=True,
        )
        self.bloco = Bloco.objects.create(nome='Bloco 3', numero='3')
        self.area = Area.objects.create(nome='Sala 301', bloco=self.bloco)

        hoje = timezone.localdate()
        # Garante um dia futuro de segunda a sexta
        amanha = hoje + timedelta(days=1)
        while amanha.weekday() > 4:
            amanha += timedelta(days=1)
        self.dia_util_futuro = amanha

    def _post_reserva(self, usuario, payload):
        request = APIRequestFactory().post('/api/reservas/areas/', payload, format='json')
        force_authenticate(request, user=usuario)
        return ReservaAreaListCreateView.as_view()(request)

    def _get_opcoes(self, usuario, parametros):
        request = APIRequestFactory().get('/api/reservas/disponibilidade/opcoes/', parametros)
        force_authenticate(request, user=usuario)
        return OpcoesDisponibilidadeView.as_view()(request)

    def test_sincronizacao_timetable_cancela_reserva_avulsa_e_notifica_com_motivo(self):
        reserva_avulsa = ReservaArea.objects.create(
            nome='Reunião de Colegiado',
            status=StatusReserva.CONFIRMADA,
            data=self.dia_util_futuro,
            horario_inicio=time(8, 20),
            horario_fim=time(10, 0),
            tipo_reserva='INTERNA',
            usuario=self.outro_servidor,
            area=self.area,
            aula=False,
        )

        periodo = PeriodoLetivo.objects.create(
            nome='2026/2',
            data_inicio=self.dia_util_futuro - timedelta(days=7),
            data_fim=self.dia_util_futuro + timedelta(days=60),
            ativo=True,
        )
        horario = HorarioTimetable.objects.create(
            edupage_id=2,
            horario_inicio=time(8, 20),
            horario_fim=time(10, 0),
        )
        celula = CelulaTimetable.objects.create(
            area=self.area,
            periodo_letivo=periodo,
            horario=horario,
            horario_inicio=time(8, 20),
            horario_fim=time(10, 0),
            disciplina='Algoritmos',
            professor='Prof. Teste',
            turma='ADS 1N',
            dia_semana=DIAS_SEMANA_MAPA[self.dia_util_futuro.weekday()],
            duracao_periodos=2,
        )

        ReservasTimetableService.gerar_reservas_das_celulas([celula], usuario=self.servidor)
        canceladas = ReservasTimetableService.cancelar_reservas_conflitantes([celula])

        self.assertEqual(canceladas, 1)
        reserva_avulsa.refresh_from_db()
        self.assertEqual(reserva_avulsa.status, StatusReserva.CANCELADA)
        self.assertIn('Algoritmos', reserva_avulsa.motivo_cancelamento)

        notificacao = Notificacao.objects.get(usuario=self.outro_servidor, reserva=reserva_avulsa)
        self.assertIn('Motivo:', notificacao.mensagem)
        self.assertIn('Algoritmos', notificacao.mensagem)

    def test_reserva_de_aula_sobrepoe_reserva_avulsa_e_nao_sobrepoe_outra_aula(self):
        reserva_avulsa = ReservaArea.objects.create(
            nome='Grupo de Estudos',
            status=StatusReserva.CONFIRMADA,
            data=self.dia_util_futuro,
            horario_inicio=time(14, 0),
            horario_fim=time(16, 0),
            tipo_reserva='INTERNA',
            usuario=self.outro_servidor,
            area=self.area,
            aula=False,
        )

        resposta_aula = self._post_reserva(self.servidor, {
            'nome': 'Aula de Programação',
            'data': self.dia_util_futuro.isoformat(),
            'horario_inicio': '14:00',
            'horario_fim': '16:00',
            'area': self.area.pk,
            'aula': True,
            'tipo_reserva': 'INTERNA',
        })
        self.assertEqual(resposta_aula.status_code, 201)

        reserva_avulsa.refresh_from_db()
        self.assertEqual(reserva_avulsa.status, StatusReserva.CANCELADA)
        self.assertIn('Aula de Programação', reserva_avulsa.motivo_cancelamento)

        notificacao = Notificacao.objects.get(usuario=self.outro_servidor, reserva=reserva_avulsa)
        self.assertIn('Aula de Programação', notificacao.mensagem)

        # Outra aula no mesmo horário não pode sobrepor
        resposta_segunda_aula = self._post_reserva(self.outro_servidor, {
            'nome': 'Segunda Aula Conflitante',
            'data': self.dia_util_futuro.isoformat(),
            'horario_inicio': '14:00',
            'horario_fim': '16:00',
            'area': self.area.pk,
            'aula': True,
            'tipo_reserva': 'INTERNA',
        })
        self.assertEqual(resposta_segunda_aula.status_code, 400)

    def test_aluno_nao_pode_criar_reserva_de_aula(self):
        resposta = self._post_reserva(self.aluno, {
            'nome': 'Tentativa de Aula por Aluno',
            'data': self.dia_util_futuro.isoformat(),
            'horario_inicio': '10:00',
            'horario_fim': '11:00',
            'area': self.area.pk,
            'aula': True,
            'tipo_reserva': 'INTERNA',
        })
        self.assertEqual(resposta.status_code, 403)

    def test_opcoes_disponibilidade_libera_horario_de_reserva_avulsa_para_aula(self):
        ReservaArea.objects.create(
            nome='Atividade Avulsa',
            status=StatusReserva.CONFIRMADA,
            data=self.dia_util_futuro,
            horario_inicio=time(10, 0),
            horario_fim=time(11, 0),
            tipo_reserva='INTERNA',
            usuario=self.outro_servidor,
            area=self.area,
            aula=False,
        )

        mes_str = self.dia_util_futuro.strftime('%Y-%m')
        dia_str = self.dia_util_futuro.isoformat()

        sem_aula = self._get_opcoes(self.servidor, {
            'tipo': 'AREA',
            'recurso': self.area.pk,
            'mes': mes_str,
        })
        self.assertEqual(sem_aula.status_code, 200)
        self.assertNotIn('10:00', sem_aula.data['horarios'].get(dia_str, []))

        com_aula = self._get_opcoes(self.servidor, {
            'tipo': 'AREA',
            'recurso': self.area.pk,
            'mes': mes_str,
            'aula': 'true',
        })
        self.assertEqual(com_aula.status_code, 200)
        self.assertIn('10:00', com_aula.data['horarios'].get(dia_str, []))
