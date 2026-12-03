from django import forms
from django.utils.translation import get_language, gettext_lazy as _
from django.contrib.auth.forms import AuthenticationForm

from .models import Servei

TEXTOS = {
    "ca": {
        "encapcalament": "Què pots compartir?", "aportacio": "La teua aportació",
        "ajuda": "La duració determina el cost: fins a 60 minuts, 1 token; fins a 120, 2; i fins a 240, 3.",
        "publicar": "Publicar servici", "publicat": "El servici s’ha publicat correctament.",
        "revisa": "Revisa el formulari:",
        "labels": ["Títol del servici", "Descripció", "Categoria", "Duració aproximada"],
        "categories": ["Reparacions", "Idiomes", "Artesania", "Tecnologia", "Benestar"],
        "selecciona": "Selecciona",
        "required": ["Indica un títol per al servici.", "Explica en què consistix el servici.", "Selecciona una categoria.", "Indica la duració aproximada."],
        "titol_max": "El títol no pot superar els 80 caràcters.",
        "desc_min": "La descripció ha de tindre almenys 20 caràcters.",
        "desc_max": "La descripció no pot superar els 500 caràcters.",
        "categoria_invalid": "La categoria seleccionada no és vàlida.",
        "duracio_invalid": "La duració ha de ser un nombre enter de minuts.",
        "duracio_min": "La duració mínima és de 15 minuts.",
        "duracio_max": "La duració màxima és de 240 minuts.",
        "duracio_multiple": "La duració ha d’avançar en blocs de 15 minuts.",
    },
    "es": {
        "encapcalament": "¿Qué puedes compartir?", "aportacio": "Tu aportación",
        "ajuda": "La duración determina el coste: hasta 60 minutos, 1 token; hasta 120, 2; y hasta 240, 3.",
        "publicar": "Publicar servicio", "publicat": "El servicio se ha publicado correctamente.",
        "revisa": "Revisa el formulario:",
        "labels": ["Título del servicio", "Descripción", "Categoría", "Duración aproximada"],
        "categories": ["Reparaciones", "Idiomas", "Artesanía", "Tecnología", "Bienestar"],
        "selecciona": "Selecciona",
        "required": ["Indica un título para el servicio.", "Explica en qué consiste el servicio.", "Selecciona una categoría.", "Indica la duración aproximada."],
        "titol_max": "El título no puede superar los 80 caracteres.",
        "desc_min": "La descripción debe tener al menos 20 caracteres.",
        "desc_max": "La descripción no puede superar los 500 caracteres.",
        "categoria_invalid": "La categoría seleccionada no es válida.",
        "duracio_invalid": "La duración debe ser un número entero de minutos.",
        "duracio_min": "La duración mínima es de 15 minutos.",
        "duracio_max": "La duración máxima es de 240 minutos.",
        "duracio_multiple": "La duración debe avanzar en bloques de 15 minutos.",
    },
}


class LoginForm(AuthenticationForm):
    """Reutilitza l’autenticació de Django amb correu i opció de recordar la sessió."""
    username = forms.EmailField(label=_("Correu"), widget=forms.EmailInput(attrs={"autocomplete": "email"}))
    password = forms.CharField(label=_("Contrasenya"), strip=False, widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}))
    remember = forms.BooleanField(label=_("Recorda’m"), required=False)
    error_messages = {"invalid_login": _("El correu o la contrasenya no són correctes."), "inactive": _("El compte no està actiu.")}


class ServeiForm(forms.ModelForm):
    """Valida camps del model; exclou oferent i cost perquè els decidix el servidor."""
    titol = forms.CharField(max_length=80)
    descripcio = forms.CharField(min_length=20, max_length=500, widget=forms.Textarea)
    duracio_minuts = forms.IntegerField(min_value=15, max_value=240, initial=60, widget=forms.NumberInput(attrs={"step": 15}))

    class Meta:
        model = Servei
        fields = ["titol", "descripcio", "categoria", "duracio_minuts"]

    def __init__(self, *args, idioma=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.textos = TEXTOS[idioma or get_language()]
        for i, field in enumerate(self.fields.values()):
            field.label = self.textos["labels"][i]
            field.error_messages["required"] = self.textos["required"][i]
        self.fields["titol"].error_messages["max_length"] = self.textos["titol_max"]
        self.fields["descripcio"].error_messages.update(min_length=self.textos["desc_min"], max_length=self.textos["desc_max"])
        self.fields["categoria"].choices = [("", self.textos["selecciona"])] + [
            (key, self.textos["categories"][i]) for i, (key, _) in enumerate(Servei.CATEGORIES)
        ]
        self.fields["categoria"].error_messages["invalid_choice"] = self.textos["categoria_invalid"]
        self.fields["duracio_minuts"].error_messages.update(
            invalid=self.textos["duracio_invalid"], min_value=self.textos["duracio_min"], max_value=self.textos["duracio_max"]
        )

    def clean_duracio_minuts(self):
        """Afig la regla de blocs de quinze minuts a les comprovacions del camp."""
        duracio = self.cleaned_data["duracio_minuts"]
        if duracio % 15:
            raise forms.ValidationError(self.textos["duracio_multiple"])
        return duracio
