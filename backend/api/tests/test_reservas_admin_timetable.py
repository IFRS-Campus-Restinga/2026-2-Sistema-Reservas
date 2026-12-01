from datetime import date, time
from uuid import uuid4

from django.test import TestCase
from rest_framework.test import APIRequestFactory, force_authenticate

from accounts.models import HubUser
from api.enumerations import TipoRecorrencia
from api.enumerations.timetable_enumerations.dia_semana_enum import DiaSemana
from api.models.area_model import Area
from api.models.bloco_model import Bloco
from api.models.recorrencia_model import Recorrencia
from api.models.reserva_area_model import ReservaArea
from api.models.timetable import CelulaTimetable, HorarioTimetable, PeriodoLetivo
from api.services.timetable.reservas_timetable_service import ReservasTimetableService
from api.views.reserva_admin_view import ReservasAdminListView


class ReservasAdminTimetableTests(TestCase):
    def setUp(self):
        self.admin = HubUser.objects.create(
            id=uuid4(),
            email='admin.timetable@example.test',
            nome='Admin',
            is_staff=True,
            is_active=True,
        )
        self.bloco = Bloco.objects.create(nome='Bloco 3', numero='3')
        self.area = Area.objects.create(nome='301', bloco=self.bloco)
        self.periodo = PeriodoLetivo.objects.create(
            nome='2026/2',
            data_inicio=date(2026, 7, 1),
            data_fim=date(2026, 12, 31),
            ativo=True,
        )
        self.horario = HorarioTimetable.objects.create(
            edupage_id=2,
            horario_inicio=time(8, 20),
            horario_fim=time(12, 0),
        )
        self.celula_quarta = CelulaTimetable.objects.create(
            area=self.area,
            periodo_letivo=self.periodo,
            horario=self.horario,
            horario_inicio=time(8, 20),
            horario_fim=time(12, 0),
            disciplina='Políticas e Legislação Desportiva',
            professor='Docente Teste',
            turma='Sup. - GDL - 5',
            dia_semana=DiaSemana.QUARTA,
            duracao_periodos=4,
        )
        self.celula_quinta = CelulaTimetable.objects.create(
            area=self.area,
            periodo_letivo=self.periodo,
            horario=self.horario,
            horario_inicio=time(8, 20),
            horario_fim=time(12, 0),
            disciplina='Outra Disciplina',
            professor='Outro Docente',
            turma='111',
            dia_semana=DiaSemana.QUINTA,
            duracao_periodos=2,
        )

    def _buscar_admin(self, parametros):
        request = APIRequestFactory().get('/api/reservas/admin/', parametros)
        force_authenticate(request, user=self.admin)
        return ReservasAdminListView.as_view()(request)

    def test_gerar_reservas_cria_recorrencia_distinta_por_celula(self):
        total = ReservasTimetableService.gerar_reservas_das_celulas(
            [self.celula_quarta, self.celula_quinta],
            usuario=self.admin,
        )
        self.assertEqual(total, 2)
        reservas = list(
            ReservaArea.objects.filter(celula_timetable__isnull=False).order_by('celula_timetable_id')
        )
        self.assertEqual(len(reservas), 2)
        self.assertNotEqual(reservas[0].recorrencia_id, reservas[1].recorrencia_id)

    def test_garantir_apenas_reservas_base_repara_recorrencia_compartilhada(self):
        usuario_sistema = ReservasTimetableService.obter_usuario_responsavel()
        recorrencia_unica = Recorrencia.objects.create(
            tipo=TipoRecorrencia.SEMANAL,
            data_inicio=self.periodo.data_inicio,
            data_fim=self.periodo.data_fim,
            usuario=usuario_sistema,
        )
        ReservaArea.objects.create(
            nome='Políticas e Legislação Desportiva (Sup. - GDL - 5)',
            status='CONFIRMADA',
            data=date(2026, 7, 1),
            horario_inicio=time(8, 20),
            horario_fim=time(12, 0),
            tipo_reserva='INTERNA',
            usuario=usuario_sistema,
            area=self.area,
            aula=True,
            recorrencia=recorrencia_unica,
            celula_timetable=self.celula_quarta,
        )
        ReservaArea.objects.create(
            nome='Outra Disciplina (111)',
            status='CONFIRMADA',
            data=date(2026, 7, 2),
            horario_inicio=time(8, 20),
            horario_fim=time(12, 0),
            tipo_reserva='INTERNA',
            usuario=usuario_sistema,
            area=self.area,
            aula=True,
            recorrencia=recorrencia_unica,
            celula_timetable=self.celula_quinta,
        )

        self.assertTrue(ReservasTimetableService.garantir_apenas_reservas_base())
        self.assertFalse(ReservasTimetableService.garantir_apenas_reservas_base())

        recorrencias_ids = list(
            ReservaArea.objects.filter(celula_timetable__isnull=False)
            .values_list('recorrencia_id', flat=True)
        )
        self.assertEqual(len(set(recorrencias_ids)), 2)

    def test_busca_admin_com_periodo_projeta_ocorrencias_semanais_da_timetable(self):
        ReservasTimetableService.gerar_reservas_das_celulas(
            [self.celula_quarta, self.celula_quinta],
            usuario=self.admin,
        )

        resposta = self._buscar_admin({
            'busca': 'Políticas e Legislação Desportiva',
            'data_inicio': '2026-11-01',
            'data_fim': '2026-11-30',
            'agrupar_recorrencias': 'true',
        })
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.data['count'], 1)
        self.assertEqual(resposta.data['total_reservas'], 4)

        item = resposta.data['results'][0]
        datas_ocorrencias = [oc['data'] for oc in item['ocorrencias']]
        self.assertEqual(
            datas_ocorrencias,
            ['2026-11-04', '2026-11-11', '2026-11-18', '2026-11-25'],
        )
        self.assertIn(item['data'], datas_ocorrencias)
        self.assertEqual(item['primeira_data'], date(2026, 7, 1))
        self.assertEqual(item['ultima_data'], date(2026, 12, 30))
        self.assertEqual(item['total_ocorrencias'], 27)

    def test_listagem_admin_sem_busca_nao_agrupa_disciplinas_distintas(self):
        ReservasTimetableService.gerar_reservas_das_celulas(
            [self.celula_quarta, self.celula_quinta],
            usuario=self.admin,
        )

        resposta = self._buscar_admin({
            'data_inicio': '2026-11-01',
            'data_fim': '2026-11-30',
            'agrupar_recorrencias': 'true',
        })
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.data['count'], 2)
        self.assertEqual(resposta.data['total_reservas'], 8)
