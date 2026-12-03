from django.conf import settings
from django.utils import translation


class SeleccionaIdioma:
    """Envolta la resposta amb l’idioma triat i conserva la preferència en sessió i cookie."""
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        idioma = request.GET.get("lang")
        if idioma in dict(settings.LANGUAGES):
            request.session["idioma_servei"] = idioma
        idioma = request.session.get("idioma_servei", request.COOKIES.get("idioma", settings.LANGUAGE_CODE))
        if idioma not in dict(settings.LANGUAGES):
            idioma = settings.LANGUAGE_CODE
        with translation.override(idioma):
            request.LANGUAGE_CODE = idioma
            response = self.get_response(request)
            response.headers["Content-Language"] = idioma
            response.set_cookie(
                "idioma", idioma, max_age=31536000, httponly=True,
                samesite="Lax", secure=settings.SESSION_COOKIE_SECURE,
            )
            return response
