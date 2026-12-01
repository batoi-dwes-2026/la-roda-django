import logging

from django.core.exceptions import PermissionDenied
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.template.loader import render_to_string
from django.utils import timezone

from .models import Intercanvi, Servei, User

logger = logging.getLogger(__name__)


class ErrorDomini(ValueError):
    pass


def calcular_cost(duracio):
    return 1 if duracio <= 60 else 2 if duracio <= 120 else 3


@transaction.atomic
def sollicitar(servei_id, sollicitant_id):
    servei = Servei.objects.select_for_update().get(pk=servei_id)
    persona = User.objects.select_for_update().get(pk=sollicitant_id)
    if not servei.actiu:
        raise ErrorDomini("El servici no està disponible.")
    if servei.oferent_id == persona.pk:
        raise ErrorDomini("No pots sol·licitar el teu propi servici.")
    if persona.saldo_tokens < servei.cost_tokens:
        raise ErrorDomini("No tens prou tokens per a este servici.")
    try:
        with transaction.atomic():
            return Intercanvi.objects.create(servei=servei, sollicitant=persona)
    except IntegrityError as error:
        raise ErrorDomini("Ja havies sol·licitat este servici.") from error


def enviar_avis(correu, titol):
    # El correu només s'intenta després del commit; una fallada SMTP no desfà els tokens.
    try:
        send_mail("Intercanvi completat", render_to_string("mail/intercanvi.txt", {"titol": titol}), None, [correu])
    except Exception:
        logger.exception("No s’ha pogut enviar l’avís de l’intercanvi completat.")


@transaction.atomic
def completar(intercanvi_id, oferent_id):
    intercanvi = Intercanvi.objects.select_for_update().get(pk=intercanvi_id)
    servei = Servei.objects.select_for_update().get(pk=intercanvi.servei_id)
    if servei.oferent_id != oferent_id:
        raise PermissionDenied
    if intercanvi.estat != "pendent":
        raise ErrorDomini("L’intercanvi no està pendent.")
    persones = {p.pk: p for p in User.objects.select_for_update().filter(
        pk__in=[oferent_id, intercanvi.sollicitant_id]
    ).order_by("pk")}
    sollicitant = persones[intercanvi.sollicitant_id]
    oferent = persones[oferent_id]
    if sollicitant.saldo_tokens < servei.cost_tokens:
        raise ErrorDomini("La persona sol·licitant ja no té prou tokens.")
    sollicitant.saldo_tokens -= servei.cost_tokens
    oferent.saldo_tokens += servei.cost_tokens
    sollicitant.save(update_fields=["saldo_tokens"])
    oferent.save(update_fields=["saldo_tokens"])
    intercanvi.estat = "completat"
    intercanvi.completat_at = timezone.now()
    intercanvi.save(update_fields=["estat", "completat_at"])
    transaction.on_commit(lambda: enviar_avis(sollicitant.email, servei.titol))
    return intercanvi


@transaction.atomic
def eliminar(servei_id, persona_id):
    servei = Servei.objects.select_for_update().get(pk=servei_id)
    if servei.oferent_id != persona_id:
        raise PermissionDenied
    if servei.intercanvis.exists():
        raise ErrorDomini("No pots eliminar un servici que ja té intercanvis.")
    servei.delete()
