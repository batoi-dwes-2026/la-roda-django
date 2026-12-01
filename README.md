# La Roda · Django

Banc del temps amb els mateixos fluxos de la [versió Laravel de La Roda](https://github.com/batoi-dwes-2026/la-roda): catàleg públic, autenticació per correu, publicació i manteniment de servicis, sol·licitud i finalització d’intercanvis amb tokens i avís per correu.

Implementació independent amb **Django 5.2 LTS, Python 3.12, MySQL 8.4 i Mailpit**. El codi i els estils partixen del comportament de La Roda a 1 de desembre de 2026; no compartix la base de dades ni les sessions de Laravel.

## Arrencada amb Docker

Només necessites Docker amb el complement Compose. Python i les dependències s’instal·len dins del contenidor.

```bash
git clone https://github.com/batoi-dwes-2026/la-roda-django.git
cd la-roda-django
cp .env.example .env
docker compose up -d --build --wait
docker compose exec web python manage.py migrate --noinput
docker compose exec web python manage.py seed_demo
```

- Aplicació: <http://localhost:8090/>
- Presentació del projecte: <http://localhost:8090/projecte>
- Recorregut tècnic: <http://localhost:8090/recorregut?nom=Aina>
- Bústia de Mailpit: <http://localhost:8026/>
- MySQL des de l’ordinador: `127.0.0.1:3307`.

Els ports són diferents dels de Laravel perquè les dos versions puguen funcionar alhora. Pots canviar `APP_PORT`, `FORWARD_DB_PORT`, `FORWARD_MAILPIT_PORT` i `FORWARD_MAILPIT_DASHBOARD_PORT` en `.env`. Dins de Docker els hosts són `mysql:3306` i `mailpit:1025`.

Per consultar els registres o parar els servicis:

```bash
docker compose logs -f web
docker compose down
```

El volum `mysql-data` conserva les dades entre arrencades. `docker compose down --volumes` elimina també les dades d’esta versió. Les variables de MySQL i el script de creació de `testing` s’apliquen quan s’inicialitza un volum buit; canviar-les després no modifica automàticament els usuaris ni les contrasenyes ja creats.

## Comptes de demostració

| Persona | Correu | Contrasenya | Tokens inicials |
| --- | --- | --- | --- |
| Aina | `aina@example.test` | `demo-password` | 3 |
| Biel | `biel@example.test` | `demo-password` | 2 |
| Carla | `carla@example.test` | `demo-password` | 1 |

`seed_demo` crea els comptes i els tres servicis que falten. Pots repetir-lo: no reinicia contrasenyes, saldos ni intercanvis existents. Les credencials de `.env.example` i dels comptes demo són exclusivament de desenvolupament.

## Recorregut funcional

1. Obri el catàleg sense sessió: mostra les habilitats actives, les persones que les oferixen i el cost.
2. Entra com Aina i publica un servici. Títol de fins a 80 caràcters, descripció d’entre 20 i 500, categoria vàlida i duració d’entre 15 i 240 minuts, en blocs de 15.
3. La duració determina el cost en servidor: fins a 60 minuts, 1 token; fins a 120, 2; fins a 240, 3. El formulari no pot imposar un altre cost ni propietari.
4. Canvia l’idioma de l’alta amb `?lang=ca` o `?lang=es`. Es recorda en la sessió i afecta les etiquetes, els errors i la confirmació. La resta de l’aplicació i l’edició estan en valencià, com en Laravel.
5. Edita o elimina un servici propi. Altres membres reben 403; un servici amb intercanvis no es pot eliminar.
6. Com Aina, sol·licita «Conversa en anglés» de Biel. Queda pendent, sense transferir tokens. No es pot demanar un servici propi, inactiu, duplicat ni sense saldo suficient.
7. Entra com Biel i marca’l com a completat. Aina passa de 3 a 2 tokens i Biel de 2 a 3. L’avís per a Aina apareix en Mailpit.
8. Repetir la finalització o enviar-la com una tercera persona no mou tokens ni genera un altre avís.

## Proves sobre MySQL

```bash
docker compose exec web python manage.py check
docker compose exec web python manage.py makemigrations --check --dry-run
docker compose exec web python manage.py test --keepdb --noinput
```

La suite usa **la base separada `testing`**, amb correu en memòria; no modifica `la_roda_django` ni envia correus a Mailpit. El script inicial de MySQL crea `testing` i dona permisos a l’usuari de desenvolupament. No uses eixe nom per a dades que vulgues conservar.

Les proves cobrixen autenticació i sessió, validació bilingüe, manteniment amb permisos, CSRF, escapament HTML, intercanvis, saldos insuficients, correu després del commit i dos intents simultanis de finalització amb connexions MySQL independents. També comproven que la càrrega demo es pot repetir.

Verificació inicial: 35 proves superades sobre MySQL 8.4, inclosa la finalització
simultània del mateix intercanvi. Les dependències estan fixades en
`requirements.txt` amb les versions utilitzades en esta comprovació.

## Desenvolupament amb Python local

Requerix Python 3.12 o superior dins de les versions compatibles amb Django 5.2, `venv`, compilador, `pkg-config` i les capçaleres client de MySQL. En Debian/Ubuntu: `python3-venv build-essential pkg-config default-libmysqlclient-dev`.

```bash
cp .env.example .env
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
docker compose up -d --wait mysql mailpit
```

En `.env`, ajusta `DB_HOST=127.0.0.1`, `DB_PORT=3307`, `MAIL_HOST=127.0.0.1` i `MAIL_PORT=1026` per executar Python fora de Docker. Mantín els ports interns originals si després tornes a executar `web` dins de Docker.

```bash
python manage.py migrate --noinput
python manage.py seed_demo
python manage.py runserver 127.0.0.1:8090
python manage.py test --keepdb --noinput
```

## Mapa del codi

| Peça | Responsabilitat | Equivalent Laravel |
| --- | --- | --- |
| `config/urls.py` | URLs i noms de ruta | `routes/web.php` |
| `banc/views.py` | Entrada HTTP, permisos, resposta i sessió | Controllers i policies |
| `banc/forms.py` | Formularis, regles i textos ca/es | Form Request i catàlegs d’idioma |
| `banc/services.py` | Cost, sol·licitud, transferència i avís | Servicis, event i listener |
| `banc/models.py` | Membres, servicis i intercanvis | Models Eloquent |
| `banc/migrations/` | Esquema versionat | Migracions |
| `banc/management/commands/seed_demo.py` | Dades demo repetibles | Seeder |
| `templates/`, `static/` | HTML escapat i estils de La Roda | Blade i `public/` |
| `banc/tests/` | Fluxos i concurrència en MySQL | Feature i Unit tests |

Els formularis HTML usen POST per a totes les escriptures, amb CSRF; no necessiten la simulació de PUT, PATCH i DELETE de Blade. La sessió i les contrasenyes es gestionen amb l’autenticació de Django.

La transferència usa `transaction.atomic()` i bloquejos `select_for_update()`. Les files de les persones es bloquegen en ordre d’identificador. El correu es programa amb `transaction.on_commit()`: una fallada SMTP es registra i no desfà un intercanvi confirmat. No hi ha encara cua persistent ni reintent automàtic dels avisos.

## Abast i continuïtat

Igual que en la versió Laravel de partida, queden pendents registre públic, recuperació de contrasenya, perfil, cancel·lació d’intercanvis, moderació i API. Els comptes de demostració permeten provar tots els fluxos implementats.

Compose usa el servidor de desenvolupament de Django. Per publicar en producció cal configurar una clau pròpia, `DJANGO_DEBUG=false`, els hosts i HTTPS, un servidor WSGI/ASGI, fitxers estàtics i un transport de correu real. Mailpit captura correus locals i no els entrega als destinataris reals.

Referències: [Django 5.2](https://docs.djangoproject.com/en/5.2/), [MySQL amb Django](https://docs.djangoproject.com/en/5.2/ref/databases/#mysql-notes) i [La Roda Laravel](https://github.com/batoi-dwes-2026/la-roda).
