from django.core import mail
from django.test import TestCase, override_settings
from django.utils.translation import override

from banc.models import Servei, User
from banc.services import enviar_avis


class IdiomesTest(TestCase):
    def test_selector_is_global_and_language_persists(self):
        response = self.client.get('/projecte?lang=es')
        self.assertContains(response, 'Banco del Tiempo')
        self.assertContains(response, 'name="lang"')
        for path, text in [('/', 'Compartimos tiempo,'), ('/login', 'Contraseña'), ('/recorregut?nom=Aina', 'Volver al catálogo')]:
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertContains(response, '<html lang="es">')
                self.assertContains(response, text)
        self.assertContains(self.client.get('/projecte?lang=de'), 'Banco del Tiempo')
        self.assertContains(self.client.get('/login?lang=ca'), 'Contrasenya')
        self.assertContains(self.client.get('/recorregut?nom=Aina'), 'Tornar al catàleg')

    def test_edit_validation_and_success_use_selected_language(self):
        user = User.objects.create_user('membre@example.test', 'password', name='Aina')
        servei = Servei.objects.create(oferent=user, titol='Títol original', descripcio='Descripció escrita pel membre de la comunitat.', categoria='idiomes', duracio_minuts=60, cost_tokens=1)
        self.client.force_login(user)
        self.client.get('/?lang=es')
        path = f'/serveis/{servei.pk}/editar'
        self.assertContains(self.client.get(path), 'Guardar cambios')
        self.assertContains(self.client.post(path, {}), 'Indica un título para el servicio.')
        response = self.client.post(path, {'titol': 'Títol original', 'descripcio': servei.descripcio, 'categoria': 'idiomes', 'duracio_minuts': 90}, follow=True)
        self.assertContains(response, 'El servicio se ha actualizado correctamente.')
        self.assertContains(response, 'Idiomas')
        self.assertContains(response, 'Títol original')
        servei.refresh_from_db()
        self.assertEqual(servei.cost_tokens, 2)

    def test_authentication_errors_and_mail_are_translated(self):
        self.client.get('/login?lang=es')
        response = self.client.post('/login', {'username': 'absent@example.test', 'password': 'incorrecta'})
        self.assertContains(response, 'El correo o la contraseña no son correctos.')
        with override('es'):
            enviar_avis('membre@example.test', 'Títol original')
        self.assertEqual(mail.outbox[0].subject, 'Intercambio completado')
        self.assertIn('Se ha completado el intercambio del servicio «Títol original».', mail.outbox[0].body)

    def test_invalid_language_defaults_to_valencian(self):
        self.assertContains(self.client.get('/login?lang=de'), 'Contrasenya')

    @override_settings(DEBUG=False)
    def test_language_is_kept_after_logout_and_on_error_pages(self):
        user = User.objects.create_user('logout@example.test', 'password', name='Aina')
        self.client.force_login(user)
        self.client.get('/?lang=es')
        self.client.post('/logout')
        self.assertContains(self.client.get('/login'), 'Contraseña')
        response = self.client.get('/pagina-inexistent')
        self.assertContains(response, 'No hemos encontrado esta página.', status_code=404)
        self.assertContains(response, 'name="lang"', status_code=404)
