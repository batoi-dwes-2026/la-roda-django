from django.core.management.base import BaseCommand
from django.db import transaction

from banc.models import Servei, User
from banc.services import calcular_cost


class Command(BaseCommand):
    help = "Crea les dades demo que falten sense esborrar ni reiniciar les existents."

    @transaction.atomic
    def handle(self, *args, **options):
        membres = {}
        for nom, saldo in [("Aina", 3), ("Biel", 2), ("Carla", 1)]:
            email = f"{nom.lower()}@example.test"
            persona = User.objects.filter(email=email).first()
            if persona is None:
                persona = User.objects.create_user(email, "demo-password", name=nom, saldo_tokens=saldo)
            membres[nom] = persona
        for nom, titol, descripcio, categoria, duracio in [
            ("Aina", "Posada a punt de bicicletes", "Ajuste frens, rodes i canvi perquè la bicicleta torne a circular amb seguretat.", "reparacions", 90),
            ("Biel", "Conversa en anglés", "Una sessió pràctica per perdre la por a parlar en situacions quotidianes.", "idiomes", 60),
            ("Carla", "Iniciació al dibuix", "T’explique proporcions i ombres amb exercicis senzills de llapis.", "artesania", 75),
        ]:
            Servei.objects.get_or_create(oferent=membres[nom], titol=titol, defaults={
                "descripcio": descripcio, "categoria": categoria, "duracio_minuts": duracio,
                "cost_tokens": calcular_cost(duracio),
            })
        self.stdout.write(self.style.SUCCESS("Dades demo disponibles: Aina, Biel i Carla."))
