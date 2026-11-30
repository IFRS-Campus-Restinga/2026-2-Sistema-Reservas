from datetime import timedelta
from uuid import uuid4

from django.utils import timezone
from rest_framework.test import APIRequestFactory, force_authenticate

from accounts.enumerations import Papel
from accounts.models import HubUser
from api.enumerations import TipoTermo
from api.enumerations.status_termo import StatusTermo
from api.enumerations.tipo_notificacao import TipoNotificacao
from api.models import Grupo, ReservaVeiculo, TermoResponsabilidade, Veiculo
from api.models.notificacao_model import Notificacao
from api.models.preferencia_notificacao_model import PreferenciaNotificacao
from api.permissions.permissoes_usuario import permissoes_do_usuario
from api.services.notificacao_service import (
    criar_notificacao_termo_operacional_analisado,
    criar_notificacao_termo_operacional_enviado,
    notificar_grupos_proximos_vencimento,
)
from api.services.preferencia_notificacao_service import TIPOS_OBRIGATORIOS, TIPOS_SOMENTE_ADMIN
from api.views.preferencia_notificacao_view import PreferenciasNotificacaoView
from .base_revisao import BaseRevisaoTests


def criar_usuario(papel):
    return HubUser.objects.create(
        id=uuid4(), email=f'{papel}.pref@example.test', nome=papel.title(), papel=papel, is_active=True,
    )


class PreferenciasNotificacaoApiTests(BaseRevisaoTests):
    def setUp(self):
        super().setUp()
        self.servidor = criar_usuario(Papel.SERVIDOR)
        self.aluno = criar_usuario(Papel.ALUNO)

    def chamar(self, usuario, metodo='get', dados=None):
        fabrica = APIRequestFactory()
        request = fabrica.put('/', dados, format='json') if metodo == 'put' else fabrica.get('/')
        force_authenticate(request, user=usuario)
        return PreferenciasNotificacaoView.as_view()(request)

    def tipos(self, resposta):
        return [item['tipo'] for item in resposta.data['preferencias']]

    def test_aluno_acessa_e_nao_ve_tipos_so_de_administrador(self):
        resposta = self.chamar(self.aluno)
        self.assertEqual(resposta.status_code, 200)
        self.assertTrue(permissoes_do_usuario(self.aluno)['configurar_notificacoes'])
        self.assertFalse(set(self.tipos(resposta)) & {tipo.value for tipo in TIPOS_SOMENTE_ADMIN})
        self.assertIn(TipoNotificacao.CONFIRMACAO_RESERVA, self.tipos(resposta))

    def test_aluno_salva_as_preferencias(self):
        resposta = self.chamar(self.aluno, 'put', [
            {'tipo': TipoNotificacao.CONFIRMACAO_RESERVA, 'no_sistema': False, 'por_email': False},
        ])
        self.assertEqual(resposta.status_code, 200)
        self.assertTrue(PreferenciaNotificacao.objects.filter(usuario=self.aluno, no_sistema=False).exists())

    def test_obrigatorias_vem_marcadas_e_ligadas(self):
        for item in self.chamar(self.servidor).data['preferencias']:
            self.assertEqual(item['obrigatoria'], item['tipo'] in {tipo.value for tipo in TIPOS_OBRIGATORIOS})
            if item['obrigatoria']:
                self.assertTrue(item['no_sistema'])

    def test_nao_permite_desligar_obrigatoria(self):
        resposta = self.chamar(self.aluno, 'put', [
            {'tipo': TipoNotificacao.TERMO_REJEITADO, 'no_sistema': False, 'por_email': False},
        ])
        self.assertEqual(resposta.status_code, 400)
        self.assertIn('no_sistema', resposta.data)
        self.assertFalse(PreferenciaNotificacao.objects.exists())

    def test_servidor_nao_ve_tipos_so_de_administrador(self):
        resposta = self.chamar(self.servidor)
        self.assertEqual(resposta.status_code, 200)
        self.assertTrue(permissoes_do_usuario(self.servidor)['configurar_notificacoes'])
        self.assertFalse(set(self.tipos(resposta)) & {tipo.value for tipo in TIPOS_SOMENTE_ADMIN})
        self.assertIn(TipoNotificacao.CONFIRMACAO_RESERVA, self.tipos(resposta))

    def test_admin_ve_todos_os_tipos_configuraveis(self):
        tipos = self.tipos(self.chamar(self.usuario))
        self.assertTrue({tipo.value for tipo in TIPOS_SOMENTE_ADMIN} <= set(tipos))
        self.assertNotIn(TipoNotificacao.REJEICAO_RESERVA, tipos)

    def test_padrao_e_receber_no_sistema_sem_email(self):
        resposta = self.chamar(self.servidor)
        self.assertFalse(resposta.data['envio_email_disponivel'])
        for item in resposta.data['preferencias']:
            self.assertTrue(item['no_sistema'])
            self.assertFalse(item['por_email'])

    def test_salva_e_devolve_as_preferencias(self):
        resposta = self.chamar(self.servidor, 'put', [
            {'tipo': TipoNotificacao.CONFIRMACAO_RESERVA, 'no_sistema': False, 'por_email': True},
        ])
        self.assertEqual(resposta.status_code, 200)
        item = next(i for i in resposta.data['preferencias'] if i['tipo'] == TipoNotificacao.CONFIRMACAO_RESERVA)
        self.assertEqual((item['no_sistema'], item['por_email']), (False, True))

        # salvar de novo atualiza a mesma linha
        self.chamar(self.servidor, 'put', [
            {'tipo': TipoNotificacao.CONFIRMACAO_RESERVA, 'no_sistema': True, 'por_email': False},
        ])
        self.assertEqual(PreferenciaNotificacao.objects.filter(usuario=self.servidor).count(), 1)

    def test_servidor_nao_salva_tipo_so_de_administrador(self):
        resposta = self.chamar(self.servidor, 'put', [
            {'tipo': TipoNotificacao.TERMO_ENVIADO, 'no_sistema': False, 'por_email': False},
        ])
        self.assertEqual(resposta.status_code, 400)
        self.assertFalse(PreferenciaNotificacao.objects.exists())

    def test_tipo_inexistente_retorna_400(self):
        resposta = self.chamar(self.usuario, 'put', [{'tipo': 'QUALQUER', 'no_sistema': True, 'por_email': False}])
        self.assertEqual(resposta.status_code, 400)


class PreferenciasNotificacaoCriacaoTests(BaseRevisaoTests):
    """Tipo desligado não gera notificação; os outros continuam normais."""

    def setUp(self):
        super().setUp()
        self.servidor = criar_usuario(Papel.SERVIDOR)
        veiculo = Veiculo.objects.create(nome='Carro', placa='ABC1234', marca='Marca',
            modelo='Modelo', capacidade=5, combustivel='Gasolina', quilometragem=0, cor='Branco')
        dados = self.dados()
        dados['usuario'] = self.servidor
        self.reserva = ReservaVeiculo.objects.create(veiculo=veiculo, destino='Campus', finalidade='Visita',
            quantidade_passageiros=2, data_devolucao_prevista=self.dia, **dados)

    def desligar(self, usuario, tipo):
        PreferenciaNotificacao.objects.create(usuario=usuario, tipo=tipo, no_sistema=False)

    def tipos(self, usuario):
        return set(Notificacao.objects.filter(usuario=usuario).values_list('tipo', flat=True))

    def test_servidor_desliga_um_tipo_e_continua_recebendo_os_outros(self):
        self.desligar(self.servidor, TipoNotificacao.RETIRADA_APROVADA)
        criar_notificacao_termo_operacional_analisado(self.reserva, TipoTermo.RETIRADA_VEICULO, StatusTermo.APROVADO)
        criar_notificacao_termo_operacional_analisado(
            self.reserva, TipoTermo.DEVOLUCAO_VEICULO, StatusTermo.REJEITADO, 'Foto ilegível')
        self.assertEqual(self.tipos(self.servidor), {TipoNotificacao.DEVOLUCAO_REJEITADA})

    def test_admin_desliga_termo_enviado(self):
        self.desligar(self.usuario, TipoNotificacao.RETIRADA_ENVIADA)
        termo = TermoResponsabilidade.objects.create(reserva=self.reserva, tipo=TipoTermo.RETIRADA_VEICULO,
            status=StatusTermo.PENDENTE, enviado_por=self.servidor, nome_original='termo.pdf')
        criar_notificacao_termo_operacional_enviado(termo)
        self.assertEqual(self.tipos(self.usuario), set())

    def test_desligar_vencimento_de_grupo(self):
        hoje = timezone.localdate()
        Grupo.objects.create(nome='Grupo', tipo_membro_permitido=Papel.ALUNO, criador=self.servidor,
            data_inicio_validade=hoje - timedelta(days=10), data_fim_validade=hoje + timedelta(days=2))
        self.desligar(self.servidor, TipoNotificacao.GRUPO_PROXIMO_VENCIMENTO)
        self.assertEqual(notificar_grupos_proximos_vencimento(self.servidor), [])
        self.assertEqual(self.tipos(self.servidor), set())

    def test_obrigatoria_chega_mesmo_com_preferencia_antiga_desligada(self):
        # Ex.: preferência salva antes de o tipo virar obrigatório.
        self.desligar(self.servidor, TipoNotificacao.RETIRADA_REJEITADA)
        criar_notificacao_termo_operacional_analisado(
            self.reserva, TipoTermo.RETIRADA_VEICULO, StatusTermo.REJEITADO, 'Foto ilegível')
        self.assertEqual(self.tipos(self.servidor), {TipoNotificacao.RETIRADA_REJEITADA})
