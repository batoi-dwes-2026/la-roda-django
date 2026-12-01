from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Exists, OuterRef, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST, require_http_methods

from .forms import LoginForm, ServeiForm, TEXTOS
from .models import Intercanvi, Servei
from .services import ErrorDomini, calcular_cost, completar, eliminar, sollicitar


class IniciarSessio(LoginView):
    template_name = "login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def form_valid(self, form):
        response = super().form_valid(form)
        self.request.session.set_expiry(1209600 if form.cleaned_data["remember"] else 0)
        return response


@require_GET
def cataleg(request):
    serveis = Servei.objects.filter(actiu=True).select_related("oferent")
    intercanvis = Intercanvi.objects.none()
    if request.user.is_authenticated:
        serveis = serveis.annotate(demanat=Exists(Intercanvi.objects.filter(
            servei_id=OuterRef("pk"), sollicitant=request.user
        )))
        intercanvis = Intercanvi.objects.filter(
            Q(sollicitant=request.user) | Q(servei__oferent=request.user)
        ).select_related("servei__oferent", "sollicitant")
    return render(request, "cataleg.html", {"serveis": serveis, "intercanvis": intercanvis})


def idioma_alta(request):
    idioma = request.GET.get("lang")
    if idioma in TEXTOS:
        request.session["idioma_servei"] = idioma
    return request.session.get("idioma_servei", "ca")


@login_required
@require_http_methods(["GET", "POST"])
def servei_nou(request):
    idioma = idioma_alta(request)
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
    return servei_nou(request)


@login_required
@require_http_methods(["GET", "POST"])
@transaction.atomic
def servei_editar(request, pk):
    servei = get_object_or_404(Servei.objects.select_for_update(), pk=pk)
    if servei.oferent_id != request.user.pk:
        raise PermissionDenied
    form = ServeiForm(request.POST if request.method == "POST" else None, instance=servei)
    if request.method == "POST" and form.is_valid():
        servei = form.save(commit=False)
        servei.cost_tokens = calcular_cost(servei.duracio_minuts)
        servei.save()
        messages.success(request, "El servici s’ha actualitzat correctament.")
        return redirect("cataleg")
    return render(request, "servei_form.html", {"form": form, "idioma": "ca", "textos": TEXTOS["ca"], "editant": True})


@login_required
@require_POST
def servei_eliminar(request, pk):
    get_object_or_404(Servei, pk=pk)
    try:
        eliminar(pk, request.user.pk)
        messages.success(request, "El servici s’ha eliminat correctament.")
    except ErrorDomini as error:
        messages.error(request, str(error))
    return redirect("cataleg")


@login_required
@require_POST
def intercanvi_nou(request, pk):
    get_object_or_404(Servei, pk=pk)
    try:
        sollicitar(pk, request.user.pk)
        messages.success(request, "La sol·licitud ha quedat pendent.")
    except ErrorDomini as error:
        messages.error(request, str(error))
    return redirect("cataleg")


@login_required
@require_POST
def intercanvi_completar(request, pk):
    get_object_or_404(Intercanvi, pk=pk)
    try:
        completar(pk, request.user.pk)
        messages.success(request, "L’intercanvi s’ha completat correctament.")
    except ErrorDomini as error:
        messages.error(request, str(error))
    return redirect("cataleg")


@require_GET
def projecte(request):
    return render(request, "projecte.html")


@require_GET
def recorregut(request):
    return render(request, "recorregut.html", {"nom": request.GET.get("nom", "Aina")})
