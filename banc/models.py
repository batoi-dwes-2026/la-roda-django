from django.contrib.auth.base_user import BaseUserManager
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinLengthValidator, MinValueValidator, MaxValueValidator
from django.db import models


class UserManager(BaseUserManager):
    """Crea comptes amb correu en lloc de nom d’usuari i guarda contrasenyes amb hash."""
    use_in_migrations = True

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Cal indicar el correu.")
        user = self.model(email=self.normalize_email(email).lower(), **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        if not extra_fields["is_staff"] or not extra_fields["is_superuser"]:
            raise ValueError("El superusuari ha de tindre permisos d’administració.")
        return self.create_user(email, password, **extra_fields)


class User(AbstractUser):
    """Membre amb correu únic i saldo inicial de tres tokens."""
    username = None
    name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    saldo_tokens = models.PositiveIntegerField(default=3)
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name"]
    objects = UserManager()

    def __str__(self):
        return self.name


class Servei(models.Model):
    """Oferta d’un membre; cada instància correspon a una fila de la base de dades."""
    CATEGORIES = [
        ("reparacions", "Reparacions"), ("idiomes", "Idiomes"),
        ("artesania", "Artesania"), ("tecnologia", "Tecnologia"), ("benestar", "Benestar"),
    ]
    oferent = models.ForeignKey(User, on_delete=models.CASCADE, related_name="serveis")
    titol = models.CharField(max_length=80)
    descripcio = models.TextField(max_length=500, validators=[MinLengthValidator(20)])
    categoria = models.CharField(max_length=30, choices=CATEGORIES)
    duracio_minuts = models.PositiveSmallIntegerField(validators=[MinValueValidator(15), MaxValueValidator(240)])
    cost_tokens = models.PositiveSmallIntegerField()
    actiu = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        indexes = [models.Index(fields=["actiu", "created_at"])]

    def __str__(self):
        return self.titol


class Intercanvi(models.Model):
    """Sol·licitud d’un servici; PROTECT impedix esborrar els registres referenciats."""
    servei = models.ForeignKey(Servei, on_delete=models.PROTECT, related_name="intercanvis")
    sollicitant = models.ForeignKey(User, on_delete=models.PROTECT, related_name="intercanvis")
    estat = models.CharField(max_length=20, choices=[("pendent", "Pendent"), ("completat", "Completat")], default="pendent")
    completat_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        constraints = [models.UniqueConstraint(fields=["servei", "sollicitant"], name="intercanvi_unic")]
        indexes = [models.Index(fields=["sollicitant", "estat"])]
