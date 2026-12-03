from django.contrib.auth.views import LogoutView
from django.urls import path

from banc import views

# Mapa URL → vista. name permet generar enllaços amb {% url %} i redirect().
# <int:pk> captura l’identificador i el passa a la vista com a enter.
urlpatterns = [
    path("", views.cataleg, name="cataleg"),
    path("login", views.IniciarSessio.as_view(), name="login"),
    path("logout", LogoutView.as_view(), name="logout"),
    path("projecte", views.projecte, name="projecte"),
    path("recorregut", views.recorregut, name="recorregut"),
    path("serveis/nou", views.servei_nou, name="serveis_nou"),
    path("serveis", views.servei_guardar, name="serveis_guardar"),
    path("serveis/<int:pk>/editar", views.servei_editar, name="serveis_editar"),
    path("serveis/<int:pk>/eliminar", views.servei_eliminar, name="serveis_eliminar"),
    path("serveis/<int:pk>/intercanvis", views.intercanvi_nou, name="intercanvis_nou"),
    path("intercanvis/<int:pk>/completar", views.intercanvi_completar, name="intercanvis_completar"),
]
