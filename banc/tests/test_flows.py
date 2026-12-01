from io import StringIO

from django.core import mail
from django.core.management import call_command
from django.test import Client, TestCase
from django.urls import reverse

from banc.models import Intercanvi, Servei, User


class FlowsTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.aina = User.objects.create_user("aina@example.test", "demo-password", name="Aina", saldo_tokens=3)
        cls.biel = User.objects.create_user("biel@example.test", "demo-password", name="Biel", saldo_tokens=2)
        cls.carla = User.objects.create_user("carla@example.test", "demo-password", name="Carla", saldo_tokens=1)
        cls.servei = Servei.objects.create(oferent=cls.biel, titol="Conversa en anglés", descripcio="Una sessió pràctica de conversa per aprendre anglés.", categoria="idiomes", duracio_minuts=60, cost_tokens=1)

    def dades(self, **canvis):
        return {"titol": "Reparar bicicletes", "descripcio": "Repare els frens i el canvi de la teua bicicleta.", "categoria": "reparacions", "duracio_minuts": 90, **canvis}

    def test_cataleg_public(self):
        response = self.client.get("/")
        self.assertContains(response, "Conversa en anglés")
        self.assertContains(response, "Biel")
        self.assertNotContains(response, "Sol·licitar servici")

    def test_servei_inactiu_no_apareix(self):
        self.servei.actiu = False
        self.servei.save()
        self.assertNotContains(self.client.get("/"), self.servei.titol)

    def test_cataleg_buit(self):
        self.servei.delete()
        self.assertContains(self.client.get("/"), "Encara no hi ha servicis actius.")

    def test_visitant_no_pot_escriure(self):
        response = self.client.post(reverse("serveis_guardar"), self.dades())
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login?next=", response.url)
        self.assertEqual(Servei.objects.count(), 1)

    def test_login_per_correu_i_logout(self):
        response = self.client.post("/login", {"username": self.aina.email, "password": "demo-password"}, follow=True)
        self.assertContains(response, "Intercanvis de Aina")
        self.assertTrue(self.client.session.get_expire_at_browser_close())
        self.client.post("/logout")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_recordar_sessio(self):
        self.client.post("/login", {"username": self.aina.email, "password": "demo-password", "remember": "on"})
        self.assertFalse(self.client.session.get_expire_at_browser_close())

    def test_login_invalid(self):
        response = self.client.post("/login", {"username": self.aina.email, "password": "incorrecta"})
        self.assertContains(response, "El correu o la contrasenya no són correctes.")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_login_no_redirigix_a_web_externa(self):
        response = self.client.post("/login", {"username": self.aina.email, "password": "demo-password", "next": "https://example.org/"})
        self.assertRedirects(response, "/")

    def test_publicar_ignora_propietari_i_cost_manipulats(self):
        self.client.force_login(self.aina)
        response = self.client.post(reverse("serveis_guardar"), self.dades(oferent=self.biel.pk, cost_tokens=0), follow=True)
        self.assertContains(response, "El servici s’ha publicat correctament.")
        servei = Servei.objects.get(titol="Reparar bicicletes")
        self.assertEqual((servei.oferent_id, servei.cost_tokens), (self.aina.pk, 2))

    def test_validacions_no_guarden_servici(self):
        self.client.force_login(self.aina)
        casos = [
            ({"titol": ""}, "Indica un títol"),
            ({"titol": "a" * 81}, "80 caràcters"),
            ({"descripcio": "curta"}, "almenys 20"),
            ({"descripcio": "a" * 501}, "500 caràcters"),
            ({"categoria": "inventada"}, "categoria seleccionada no és vàlida"),
            ({"duracio_minuts": 0}, "mínima és de 15"),
            ({"duracio_minuts": 241}, "màxima és de 240"),
            ({"duracio_minuts": 16}, "blocs de 15"),
            ({"duracio_minuts": "abc"}, "nombre enter"),
        ]
        for canvis, missatge in casos:
            with self.subTest(canvis=canvis):
                response = self.client.post("/serveis", self.dades(**canvis))
                self.assertContains(response, missatge)
                self.assertEqual(Servei.objects.count(), 1)

    def test_castella_recordat_en_sessio_i_errors(self):
        self.client.force_login(self.aina)
        self.assertContains(self.client.get("/serveis/nou?lang=es"), "¿Qué puedes compartir?")
        self.assertContains(self.client.get("/serveis/nou"), "Título del servicio")
        response = self.client.post("/serveis", self.dades(duracio_minuts=241))
        self.assertContains(response, "La duración máxima es de 240 minutos.")
        self.assertEqual(Servei.objects.count(), 1)

    def test_publicacio_en_castella(self):
        self.client.force_login(self.aina)
        self.client.get("/serveis/nou?lang=es")
        response = self.client.post("/serveis", self.dades(), follow=True)
        self.assertContains(response, "El servicio se ha publicado correctamente.")
        self.assertEqual(Servei.objects.get(titol="Reparar bicicletes").cost_tokens, 2)

    def test_idioma_invalid_no_contamina_sessio(self):
        self.client.force_login(self.aina)
        self.assertContains(self.client.get("/serveis/nou?lang=fr"), "Què pots compartir?")

    def test_editar_recalcula_cost(self):
        self.client.force_login(self.biel)
        response = self.client.post(reverse("serveis_editar", args=[self.servei.pk]), self.dades(duracio_minuts=135))
        self.assertRedirects(response, "/")
        self.servei.refresh_from_db()
        self.assertEqual((self.servei.cost_tokens, self.servei.oferent_id), (3, self.biel.pk))

    def test_tercer_no_pot_editar_ni_eliminar(self):
        self.client.force_login(self.aina)
        for nom in ["serveis_editar", "serveis_eliminar"]:
            with self.subTest(nom=nom):
                self.assertEqual(self.client.post(reverse(nom, args=[self.servei.pk]), self.dades()).status_code, 403)
        self.servei.refresh_from_db()
        self.assertEqual(self.servei.titol, "Conversa en anglés")

    def test_eliminar_servici_sense_intercanvis(self):
        self.client.force_login(self.biel)
        self.assertRedirects(self.client.post(reverse("serveis_eliminar", args=[self.servei.pk])), "/")
        self.assertFalse(Servei.objects.filter(pk=self.servei.pk).exists())

    def test_no_elimina_servici_amb_intercanvis(self):
        Intercanvi.objects.create(servei=self.servei, sollicitant=self.aina)
        self.client.force_login(self.biel)
        response = self.client.post(reverse("serveis_eliminar", args=[self.servei.pk]), follow=True)
        self.assertContains(response, "No pots eliminar un servici que ja té intercanvis.")
        self.assertTrue(Servei.objects.filter(pk=self.servei.pk).exists())

    def test_sollicitar_no_mou_tokens(self):
        self.client.force_login(self.aina)
        self.assertRedirects(self.client.post(reverse("intercanvis_nou", args=[self.servei.pk])), "/")
        self.assertEqual(Intercanvi.objects.get().estat, "pendent")
        self.aina.refresh_from_db()
        self.biel.refresh_from_db()
        self.assertEqual((self.aina.saldo_tokens, self.biel.saldo_tokens), (3, 2))
        self.assertEqual(len(mail.outbox), 0)

    def test_sollicitud_propia_rebutjada(self):
        self.client.force_login(self.biel)
        response = self.client.post(reverse("intercanvis_nou", args=[self.servei.pk]), follow=True)
        self.assertContains(response, "No pots sol·licitar el teu propi servici.")
        self.assertEqual(Intercanvi.objects.count(), 0)

    def test_sollicitud_sense_saldo_rebutjada(self):
        self.servei.cost_tokens = 2
        self.servei.save()
        self.client.force_login(self.carla)
        response = self.client.post(reverse("intercanvis_nou", args=[self.servei.pk]), follow=True)
        self.assertContains(response, "No tens prou tokens")
        self.assertEqual(Intercanvi.objects.count(), 0)

    def test_sollicitud_inactiva_rebutjada(self):
        self.servei.actiu = False
        self.servei.save()
        self.client.force_login(self.aina)
        self.client.post(reverse("intercanvis_nou", args=[self.servei.pk]))
        self.assertEqual(Intercanvi.objects.count(), 0)

    def test_sollicitud_duplicada_rebutjada(self):
        self.client.force_login(self.aina)
        url = reverse("intercanvis_nou", args=[self.servei.pk])
        self.client.post(url)
        response = self.client.post(url, follow=True)
        self.assertContains(response, "Ja havies sol·licitat este servici.")
        self.assertEqual(Intercanvi.objects.count(), 1)

    def test_completar_transferix_tokens_i_envia_un_avis(self):
        intercanvi = Intercanvi.objects.create(servei=self.servei, sollicitant=self.aina)
        self.client.force_login(self.biel)
        with self.captureOnCommitCallbacks(execute=True):
            self.assertRedirects(self.client.post(reverse("intercanvis_completar", args=[intercanvi.pk])), "/")
        self.aina.refresh_from_db()
        self.biel.refresh_from_db()
        intercanvi.refresh_from_db()
        self.assertEqual((self.aina.saldo_tokens, self.biel.saldo_tokens), (2, 3))
        self.assertEqual(intercanvi.estat, "completat")
        self.assertIsNotNone(intercanvi.completat_at)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.aina.email])
        self.assertIn(self.servei.titol, mail.outbox[0].body)

    def test_completar_dos_vegades_no_duplica_transferencia_ni_correu(self):
        intercanvi = Intercanvi.objects.create(servei=self.servei, sollicitant=self.aina)
        self.client.force_login(self.biel)
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(reverse("intercanvis_completar", args=[intercanvi.pk]))
            response = self.client.post(reverse("intercanvis_completar", args=[intercanvi.pk]), follow=True)
        self.assertContains(response, "L’intercanvi no està pendent.")
        self.aina.refresh_from_db()
        self.assertEqual(self.aina.saldo_tokens, 2)
        self.assertEqual(len(mail.outbox), 1)

    def test_només_oferent_pot_completar(self):
        intercanvi = Intercanvi.objects.create(servei=self.servei, sollicitant=self.aina)
        for persona in [self.aina, self.carla]:
            with self.subTest(persona=persona.name), self.captureOnCommitCallbacks(execute=True):
                self.client.force_login(persona)
                self.assertEqual(self.client.post(reverse("intercanvis_completar", args=[intercanvi.pk])).status_code, 403)
        intercanvi.refresh_from_db()
        self.assertEqual(intercanvi.estat, "pendent")
        self.assertEqual(len(mail.outbox), 0)

    def test_saldo_insuficient_en_completar_conserva_dades(self):
        intercanvi = Intercanvi.objects.create(servei=self.servei, sollicitant=self.aina)
        self.aina.saldo_tokens = 0
        self.aina.save()
        self.client.force_login(self.biel)
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(reverse("intercanvis_completar", args=[intercanvi.pk]), follow=True)
        self.assertContains(response, "ja no té prou tokens")
        self.biel.refresh_from_db()
        intercanvi.refresh_from_db()
        self.assertEqual((self.biel.saldo_tokens, intercanvi.estat), (2, "pendent"))
        self.assertEqual(len(mail.outbox), 0)

    def test_intercanvis_privats_al_cataleg(self):
        Intercanvi.objects.create(servei=self.servei, sollicitant=self.aina)
        self.client.force_login(self.carla)
        response = self.client.get("/")
        self.assertEqual(len(response.context["intercanvis"]), 0)

    def test_escriptures_exigixen_post(self):
        self.client.force_login(self.biel)
        self.assertEqual(self.client.get(reverse("serveis_eliminar", args=[self.servei.pk])).status_code, 405)
        self.assertEqual(self.client.get("/logout").status_code, 405)
        self.assertTrue(Servei.objects.filter(pk=self.servei.pk).exists())

    def test_csrf_rebutja_escriptura_sense_token(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.aina)
        self.assertEqual(client.post("/serveis", self.dades()).status_code, 403)
        self.assertEqual(Servei.objects.count(), 1)

    def test_textos_escapats(self):
        self.servei.titol = "<script>alert(1)</script>"
        self.servei.save()
        response = self.client.get("/")
        self.assertContains(response, "&lt;script&gt;")
        self.assertNotContains(response, "<script>")
        self.assertContains(self.client.get("/recorregut?nom=<script>x</script>"), "&lt;script&gt;")

    def test_projecte_i_recorregut(self):
        self.assertContains(self.client.get("/projecte"), "El teu temps")
        self.assertContains(self.client.get("/recorregut?nom=Aina"), "Hola, Aina!")

    def test_recurs_inexistent_dona_404(self):
        self.client.force_login(self.aina)
        self.assertEqual(self.client.post(reverse("intercanvis_nou", args=[999999])).status_code, 404)

    def test_seed_demo_repetible_sense_reiniciar_saldos(self):
        call_command("seed_demo", stdout=StringIO())
        call_command("seed_demo", stdout=StringIO())
        self.assertEqual(User.objects.count(), 3)
        self.assertEqual(Servei.objects.count(), 3)
        self.aina.refresh_from_db()
        self.assertEqual(self.aina.saldo_tokens, 3)
