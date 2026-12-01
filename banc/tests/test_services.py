from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from django.core import mail
from django.db import connections
from django.test import SimpleTestCase, TransactionTestCase, override_settings

from banc.models import Intercanvi, Servei, User
from banc.services import ErrorDomini, calcular_cost, completar


class CostTest(SimpleTestCase):
    def test_cost_als_limits(self):
        for minuts, tokens in [(15, 1), (60, 1), (75, 2), (120, 2), (135, 3), (240, 3)]:
            with self.subTest(minuts=minuts):
                self.assertEqual(calcular_cost(minuts), tokens)


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class ConcurrenciaTest(TransactionTestCase):
    def test_dos_complecions_simultanies_transferixen_una_vegada(self):
        aina = User.objects.create_user("aina@example.test", "demo-password", name="Aina", saldo_tokens=3)
        biel = User.objects.create_user("biel@example.test", "demo-password", name="Biel", saldo_tokens=2)
        servei = Servei.objects.create(oferent=biel, titol="Conversa", descripcio="Una sessió pràctica de conversa.", categoria="idiomes", duracio_minuts=60, cost_tokens=1)
        intercanvi = Intercanvi.objects.create(servei=servei, sollicitant=aina)
        barrera = Barrier(2)

        def intentar():
            connections.close_all()
            try:
                barrera.wait(timeout=10)
                completar(intercanvi.pk, biel.pk)
                return "completat"
            except ErrorDomini:
                return "rebutjat"
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as executor:
            resultats = list(executor.map(lambda _: intentar(), range(2)))
        self.assertCountEqual(resultats, ["completat", "rebutjat"])
        aina.refresh_from_db()
        biel.refresh_from_db()
        self.assertEqual((aina.saldo_tokens, biel.saldo_tokens), (2, 3))
        self.assertEqual(len(mail.outbox), 1)
