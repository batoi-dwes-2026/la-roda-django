from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Exists, OuterRef, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import get_language, gettext as _
from django.views.decorators.http import require_GET, require_POST, require_http_methods

from .forms import LoginForm, ServeiForm, TEXTOS
from .models import Intercanvi, Servei
from .services import ErrorDomini, calcular_cost, completar, eliminar, sollicitar


class IniciarSessio(LoginView):
    """Adapta el login de Django al formulari i a la plantilla del projecte."""
    template_name = "login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def form_valid(self, form):
        response = super().form_valid(form)
        self.request.session.set_expiry(1209600 if form.cleaned_data["remember"] else 0)
        return response


@require_GET
def cataleg(request):
    """Consulta els servicis actius i passa les dades a la plantilla HTML."""
    serveis = Servei.objects.filter(actiu=True).select_related("oferent")
    intercanvis = Intercanvi.objects.none()
    if request.user.is_authenticated:
        # Exists calcula si ja l’hem demanat sense fer una consulta per cada servici.
        # OuterRef enllaça la subconsulta amb la clau del servici de la consulta exterior.
        serveis = serveis.annotate(demanat=Exists(Intercanvi.objects.filter(
            servei_id=OuterRef("pk"), sollicitant=request.user
        )))
        intercanvis = Intercanvi.objects.filter(
            Q(sollicitant=request.user) | Q(servei__oferent=request.user)
        ).select_related("servei__oferent", "sollicitant")
    return render(request, "cataleg.html", {"serveis": serveis, "intercanvis": intercanvis})


# Els decoradors exigixen sessió i limiten els verbs HTTP admesos.
# Els formularis POST inclouen CSRF en la plantilla per validar-ne el token.
@login_required
@require_http_methods(["GET", "POST"])
def servei_nou(request):
    """GET mostra el formulari; POST valida i guarda el servici de l’usuari actual."""
    idioma = get_language()
    form = ServeiForm(request.POST if request.method == "POST" else None, idioma=idioma)
    if request.method == "POST" and form.is_valid():
        servei = form.save(commit=False)
        servei.oferent = request.user
        servei.cost_tokens = calcular_cost(servei.duracio_minuts)
        servei.save()
        messages.success(request, TEXTOS[idioma]["publicat"])
        return redirect("cataleg")
    return render(request, "servei_form.html", {"form": form, "idioma": idioma, "textos": TEXTOS[idioma]})


@login_required
@require_POST
def servei_guardar(request):
    """Reutilitza la creació des de la ruta POST /serveis."""
    return servei_nou(request)


@login_required
@require_http_methods(["GET", "POST"])
@transaction.atomic
def servei_editar(request, pk):
    """Carrega el servici amb bloqueig i permet editar-lo només al seu oferent."""
    servei = get_object_or_404(Servei.objects.select_for_update(), pk=pk)
    if servei.oferent_id != request.user.pk:
        raise PermissionDenied
    form = ServeiForm(request.POST if request.method == "POST" else None, instance=servei, idioma=get_language())
    if request.method == "POST" and form.is_valid():
        servei = form.save(commit=False)
        servei.cost_tokens = calcular_cost(servei.duracio_minuts)
        servei.save()
        messages.success(request, _("El servici s’ha actualitzat correctament."))
        return redirect("cataleg")
    return render(request, "servei_form.html", {"form": form, "idioma": get_language(), "textos": TEXTOS[get_language()], "editant": True})


@login_required
@require_POST
def servei_eliminar(request, pk):
    """Comprova que existix i transforma els errors de negoci en missatges."""
    get_object_or_404(Servei, pk=pk)
    try:
        eliminar(pk, request.user.pk)
        messages.success(request, _("El servici s’ha eliminat correctament."))
    except ErrorDomini as error:
        messages.error(request, str(error))
    return redirect("cataleg")


@login_required
@require_POST
def intercanvi_nou(request, pk):
    """Delega la sol·licitud en el servici de domini i torna al catàleg."""
    get_object_or_404(Servei, pk=pk)
    try:
        sollicitar(pk, request.user.pk)
        messages.success(request, _("La sol·licitud ha quedat pendent."))
    except ErrorDomini as error:
        messages.error(request, str(error))
    return redirect("cataleg")


@login_required
@require_POST
def intercanvi_completar(request, pk):
    """Demana completar l’intercanvi; els permisos i tokens es revisen en completar()."""
    get_object_or_404(Intercanvi, pk=pk)
    try:
        completar(pk, request.user.pk)
        messages.success(request, _("L’intercanvi s’ha completat correctament."))
    except ErrorDomini as error:
        messages.error(request, str(error))
    return redirect("cataleg")


@require_GET
def projecte(request):
    """Retorna una pàgina informativa sense consultar la base de dades."""
    return render(request, "projecte.html")


@require_GET
def recorregut(request):
    """Exemple de dada de la URL: ?nom=Biel substituïx el nom per defecte."""
    return render(request, "recorregut.html", {"nom": request.GET.get("nom", "Aina")})
