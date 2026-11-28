from uuid import uuid4

from django.test import TestCase
from rest_framework.test import APIRequestFactory, force_authenticate

from accounts.models import HubUser
from api.enumerations.guia import Guia
from api.views.guia_view import MarcarGuiaVistoView


class MarcarGuiaVistoTests(TestCase):
    def setUp(self):
        self.usuario = HubUser.objects.create(id=uuid4(), email='guia@example.test', nome='Aluno', is_active=True)

    def marcar(self, guia, usuario=None):
        request = APIRequestFactory().patch('/')
        if usuario is not False:
            force_authenticate(request, user=usuario or self.usuario)
        return MarcarGuiaVistoView.as_view()(request, guia=guia)

    def test_usuario_novo_nao_viu_nenhum_guia(self):
        self.assertEqual(self.usuario.guias_vistos, [])

    def test_marca_guia_como_visto(self):
        resposta = self.marcar('home')
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.data['guias_vistos'], ['home'])
        self.usuario.refresh_from_db()
        self.assertEqual(self.usuario.guias_vistos, ['home'])

    def test_marcar_de_novo_nao_duplica(self):
        self.marcar('home')
        self.marcar('home')
        self.usuario.refresh_from_db()
        self.assertEqual(self.usuario.guias_vistos, ['home'])

    def test_guia_invalido_retorna_400(self):
        self.assertEqual(self.marcar('qualquer-coisa').status_code, 400)
        self.usuario.refresh_from_db()
        self.assertEqual(self.usuario.guias_vistos, [])

    def test_exige_autenticacao(self):
        self.assertIn(self.marcar('home', usuario=False).status_code, (401, 403))

    def test_sincronizacao_com_hub_preserva_guias_vistos(self):
        self.marcar('minhas_reservas')
        HubUser.objects.sincronizar(
            str(self.usuario.id),
            {'email': self.usuario.email, 'username': 'Aluno', 'access_profile': '', 'is_active': True},
            '',
        )
        self.usuario.refresh_from_db()
        self.assertEqual(self.usuario.guias_vistos, ['minhas_reservas'])

    def test_aceita_todos_os_guias_do_sistema(self):
        for guia in Guia.values:
            self.assertEqual(self.marcar(guia).status_code, 200)
        self.usuario.refresh_from_db()
        self.assertEqual(sorted(self.usuario.guias_vistos), sorted(Guia.values))
