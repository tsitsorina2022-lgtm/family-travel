
import os
import secrets
from datetime import date, datetime

import psycopg
from psycopg import sql
from psycopg.rows import dict_row
from dotenv import load_dotenv

from flask import (
    Flask,
    request,
    redirect,
    url_for,
    render_template,
    abort,
    session,
)

# ==========================================
# НАСТРОЙКИ
# ==========================================

load_dotenv()

app = Flask(__name__)
app.secret_key = (
    os.getenv("FLASK_SECRET_KEY")
    or secrets.token_hex(32)
)


# ==========================================
# ПОДКЛЮЧЕНИЕ К POSTGRESQL
# ==========================================

def get_db():
    return psycopg.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("DB_NAME", "planner"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD"),
        row_factory=dict_row,
        connect_timeout=5,
    )


# ==========================================
# ОПИСАНИЕ 9 ТАБЛИЦ
# ==========================================

TABLES = {
    "trips": {
        "title": "Поездки",
        "pk": ["id"],
        "fields": {
            "id": ("ID", "auto"),
            "title": ("Название", "text"),
            "starts_on": ("Дата начала", "date"),
            "ends_on": ("Дата окончания", "date"),
        },
    },
    "users": {
        "title": "Участники",
        "pk": ["id"],
        "fields": {
            "id": ("ID", "auto"),
            "name": ("ФИО", "text"),
            "phone": ("Телефон", "tel"),
        },
    },
    "places": {
        "title": "Места посещения",
        "pk": ["id"],
        "fields": {
            "id": ("ID", "auto"),
            "name": ("Название", "text"),
            "city": ("Город / район", "text"),
            "address": ("Адрес", "text"),
        },
    },
    "lodgings": {
        "title": "Гостиницы",
        "pk": ["id"],
        "fields": {
            "id": ("ID", "auto"),
            "name": ("Название", "text"),
            "city": ("Город", "text"),
            "address": ("Адрес", "text"),
        },
    },
    "eateries": {
        "title": "Кафе и рестораны",
        "pk": ["id"],
        "fields": {
            "id": ("ID", "auto"),
            "name": ("Название", "text"),
            "cuisine": ("Кухня", "text"),
            "address": ("Адрес", "text"),
        },
    },
    "trip_members": {
        "title": "Участники поездок",
        "pk": ["trip_id", "user_id"],
        "fields": {
            "trip_id": ("Поездка", "fk:trips:title"),
            "user_id": ("Участник", "fk:users:name"),
            "role": (
                "Роль",
                "choice:организатор,участник",
            ),
        },
    },
    "visits": {
        "title": "Посещения мест",
        "pk": ["trip_id", "place_id", "visited_on"],
        "fields": {
            "trip_id": ("Поездка", "fk:trips:title"),
            "place_id": ("Место", "fk:places:name"),
            "visited_on": ("Дата посещения", "date"),
        },
    },
    "stays": {
        "title": "Проживание",
        "pk": ["trip_id", "lodging_id", "check_in"],
        "fields": {
            "trip_id": ("Поездка", "fk:trips:title"),
            "lodging_id": ("Гостиница", "fk:lodgings:name"),
            "check_in": ("Заезд", "datetime-local"),
            "check_out": ("Выезд", "datetime-local"),
        },
    },
    "meals": {
        "title": "Питание",
        "pk": [
            "trip_id",
            "eatery_id",
            "eaten_on",
            "meal_type",
        ],
        "fields": {
            "trip_id": ("Поездка", "fk:trips:title"),
            "eatery_id": ("Заведение", "fk:eateries:name"),
            "eaten_on": ("Дата", "date"),
            "meal_type": (
                "Приём пищи",
                "choice:завтрак,обед,ужин",
            ),
        },
    },
}


# ==========================================
# ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
# ==========================================

def get_config(table):
    if table not in TABLES:
        abort(404, "Таблица не найдена")
    return TABLES[table]


def sql_columns(names):
    return sql.SQL(", ").join(
        sql.Identifier(name) for name in names
    )


def sql_primary_key(names):
    return sql.SQL(" AND ").join(
        sql.SQL("{} = %s").format(sql.Identifier(name))
        for name in names
    )


def get_keys(table):
    values = request.args.getlist("pk")

    if len(values) != len(TABLES[table]["pk"]):
        abort(400, "Неверный ключ записи")

    if any(not value for value in values):
        abort(400, "Пустой ключ записи")

    return values


def format_input(value):
    if value is None:
        return ""

    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%dT%H:%M")

    if isinstance(value, date):
        return value.isoformat()

    return str(value)


def format_display(value):
    if value is None:
        return "—"

    if isinstance(value, datetime):
        return value.strftime("%d.%m.%Y %H:%M")

    if isinstance(value, date):
        return value.strftime("%d.%m.%Y")

    return str(value)


def get_primary_values(record, config):
    return [
        format_input(record[name])
        for name in config["pk"]
    ]


def get_form_values(config):
    values = {}

    for name, field in config["fields"].items():
        if field[1] == "auto":
            continue

        values[name] = request.form.get(
            name, ""
        ).strip()

    return values


def get_record(table, keys):
    config = get_config(table)

    query = sql.SQL(
        "SELECT * FROM {} WHERE {}"
    ).format(
        sql.Identifier(table),
        sql_primary_key(config["pk"]),
    )

    with get_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute(query, keys)
            return cursor.fetchone()


def get_options():
    options = {}

    with get_db() as conn:
        with conn.cursor() as cursor:
            for config in TABLES.values():
                for label, field_type in config["fields"].values():

                    if not field_type.startswith("fk:"):
                        continue

                    _, ref_table, display = field_type.split(":")

                    if ref_table in options:
                        continue

                    query = sql.SQL(
                        "SELECT id, {} AS label "
                        "FROM {} ORDER BY {}"
                    ).format(
                        sql.Identifier(display),
                        sql.Identifier(ref_table),
                        sql.Identifier(display),
                    )

                    cursor.execute(query)
                    options[ref_table] = cursor.fetchall()

    return options


def get_display_maps(options):
    return {
        table: {
            str(item["id"]): item["label"]
            for item in rows
        }
        for table, rows in options.items()
    }


# ==========================================
# ОБРАБОТКА ОШИБОК БАЗЫ
# ==========================================

def database_error(error):
    messages = {
        "23505": "Такая запись уже существует.",
        "23503": (
            "Невозможно выполнить операцию. "
            "Запись связана с другими данными."
        ),
        "23502": "Не заполнено обязательное поле.",
        "23514": "Данные нарушают ограничения базы данных.",
        "22007": "Неверный формат даты.",
        "22008": "Некорректная дата.",
        "22001": "Превышена допустимая длина текста.",
        "22P02": "Неверный формат значения.",
    }

    message = messages.get(
        error.sqlstate,
        "Произошла ошибка при работе с базой данных.",
    )

    if error.diag and error.diag.message_primary:
        message += " " + error.diag.message_primary

    return message


# ==========================================
# ЗАЩИТА ФОРМ
# ==========================================

def get_csrf_token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(32)

    return session["csrf"]


def verify_csrf():
    expected = get_csrf_token()
    actual = request.form.get("csrf", "")

    if not secrets.compare_digest(expected, actual):
        abort(400, "Недействительный токен формы")


@app.context_processor
def inject_helpers():
    return {
        "tables": TABLES,
        "format_display": format_display,
        "format_input": format_input,
        "get_primary_values": get_primary_values,
        "csrf_token": get_csrf_token(),
    }


# ==========================================
# ОТОБРАЖЕНИЕ HTML-ШАБЛОНОВ
# ==========================================

def render_page(**context):
    context.setdefault("current_table", "")
    context.setdefault("error", None)

    return render_template(
        "index.html",
        **context
    )


# ==========================================
# ГЛАВНАЯ СТРАНИЦА И ПОИСК
# ==========================================

@app.route("/")
def home():
    search = request.args.get("q", "").strip()

    with get_db() as conn:
        with conn.cursor() as cursor:

            query = """
                SELECT
                    t.id,
                    t.title,
                    t.starts_on,
                    t.ends_on,
                    COUNT(tm.user_id) AS members
                FROM trips t
                LEFT JOIN trip_members tm
                    ON tm.trip_id = t.id
            """

            params = []

            if search:
                query += " WHERE t.title ILIKE %s"
                params.append(f"%{search}%")

            query += """
                GROUP BY
                    t.id,
                    t.title,
                    t.starts_on,
                    t.ends_on
                ORDER BY t.starts_on
            """

            cursor.execute(query, params)
            trips = cursor.fetchall()

            places = []

            if search:
                cursor.execute(
                    """
                    SELECT id, name, city
                    FROM places
                    WHERE name ILIKE %s
                       OR city ILIKE %s
                    ORDER BY name
                    """,
                    (
                        f"%{search}%",
                        f"%{search}%",
                    )
                )
                places = cursor.fetchall()

    return render_page(
        page="home",
        search=search,
        trips=trips,
        places=places,
    )


# ==========================================
# ДЕТАЛЬНАЯ СТРАНИЦА ПОЕЗДКИ
# ==========================================

@app.route("/trip/<int:trip_id>")
def trip_detail(trip_id):
    with get_db() as conn:
        with conn.cursor() as cursor:

            cursor.execute(
                """
                SELECT *
                FROM trips
                WHERE id = %s
                """,
                (trip_id,)
            )
            trip = cursor.fetchone()

            if trip is None:
                abort(404, "Поездка не найдена")

            cursor.execute(
                """
                SELECT
                    u.name,
                    tm.role
                FROM trip_members tm
                JOIN users u
                    ON u.id = tm.user_id
                WHERE tm.trip_id = %s
                ORDER BY
                    CASE
                        WHEN tm.role = 'организатор'
                        THEN 0
                        ELSE 1
                    END,
                    u.name
                """,
                (trip_id,)
            )
            members = cursor.fetchall()

            cursor.execute(
                """
                SELECT
                    p.name,
                    p.city,
                    v.visited_on
                FROM visits v
                JOIN places p
                    ON p.id = v.place_id
                WHERE v.trip_id = %s
                ORDER BY v.visited_on, p.name
                """,
                (trip_id,)
            )
            visits = cursor.fetchall()

            cursor.execute(
                """
                SELECT
                    l.name,
                    s.check_in,
                    s.check_out
                FROM stays s
                JOIN lodgings l
                    ON l.id = s.lodging_id
                WHERE s.trip_id = %s
                ORDER BY s.check_in
                """,
                (trip_id,)
            )
            stays = cursor.fetchall()

            cursor.execute(
                """
                SELECT
                    e.name,
                    m.eaten_on,
                    m.meal_type
                FROM meals m
                JOIN eateries e
                    ON e.id = m.eatery_id
                WHERE m.trip_id = %s
                ORDER BY m.eaten_on
                """,
                (trip_id,)
            )
            meals = cursor.fetchall()

    return render_page(
        page="detail",
        trip=trip,
        members=members,
        visits=visits,
        stays=stays,
        meals=meals,
    )


# ==========================================
# ПРОСМОТР ТАБЛИЦ
# ==========================================

def show_table(table, error=None):
    config = get_config(table)

    query = sql.SQL(
        "SELECT * FROM {} ORDER BY {}"
    ).format(
        sql.Identifier(table),
        sql_columns(config["pk"]),
    )

    with get_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute(query)
            records = cursor.fetchall()

    options = get_options()

    return render_page(
        page="list",
        current_table=table,
        config=config,
        records=records,
        display_maps=get_display_maps(options),
        error=error,
    )


@app.route("/table/<table>")
def list_records(table):
    return show_table(table)


# ==========================================
# ДОБАВЛЕНИЕ ЗАПИСИ
# ==========================================

@app.route(
    "/table/<table>/add",
    methods=["GET", "POST"]
)
def add_record(table):
    config = get_config(table)
    values = {}
    error = None

    if request.method == "POST":
        verify_csrf()
        values = get_form_values(config)

        if not all(values.values()):
            error = "Заполните все обязательные поля."
        else:
            names = list(values.keys())

            placeholders = sql.SQL(", ").join(
                sql.Placeholder() for _ in names
            )

            query = sql.SQL(
                "INSERT INTO {} ({}) VALUES ({})"
            ).format(
                sql.Identifier(table),
                sql_columns(names),
                placeholders,
            )

            try:
                with get_db() as conn:
                    with conn.cursor() as cursor:
                        cursor.execute(
                            query,
                            [values[name] for name in names],
                        )

                return redirect(
                    url_for("list_records", table=table)
                )

            except psycopg.Error as error_db:
                error = database_error(error_db)

    return render_page(
        page="form",
        current_table=table,
        config=config,
        heading="Добавление записи",
        values=values,
        options=get_options(),
        error=error,
    )


# ==========================================
# РЕДАКТИРОВАНИЕ ЗАПИСИ
# ==========================================

@app.route(
    "/table/<table>/edit",
    methods=["GET", "POST"]
)
def edit_record(table):
    config = get_config(table)
    keys = get_keys(table)

    record = get_record(table, keys)

    if record is None:
        abort(404, "Запись не найдена")

    values = {
        name: format_input(record[name])
        for name, field in config["fields"].items()
        if field[1] != "auto"
    }

    error = None

    if request.method == "POST":
        verify_csrf()
        values = get_form_values(config)

        if not all(values.values()):
            error = "Заполните все обязательные поля."
        else:
            names = list(values.keys())

            assignments = sql.SQL(", ").join(
                sql.SQL("{} = %s").format(
                    sql.Identifier(name)
                )
                for name in names
            )

            query = sql.SQL(
                "UPDATE {} SET {} WHERE {}"
            ).format(
                sql.Identifier(table),
                assignments,
                sql_primary_key(config["pk"]),
            )

            parameters = (
                [values[name] for name in names] + keys
            )

            try:
                with get_db() as conn:
                    with conn.cursor() as cursor:
                        cursor.execute(query, parameters)

                return redirect(
                    url_for("list_records", table=table)
                )

            except psycopg.Error as error_db:
                error = database_error(error_db)

    return render_page(
        page="form",
        current_table=table,
        config=config,
        heading="Редактирование записи",
        values=values,
        options=get_options(),
        error=error,
    )


# ==========================================
# УДАЛЕНИЕ ЗАПИСИ
# ==========================================

@app.route(
    "/table/<table>/delete",
    methods=["POST"]
)
def delete_record(table):
    verify_csrf()

    config = get_config(table)
    keys = get_keys(table)

    query = sql.SQL(
        "DELETE FROM {} WHERE {}"
    ).format(
        sql.Identifier(table),
        sql_primary_key(config["pk"]),
    )

    try:
        with get_db() as conn:
            with conn.cursor() as cursor:
                cursor.execute(query, keys)

    except psycopg.Error as error_db:
        return show_table(
            table,
            error=database_error(error_db),
        ), 409

    return redirect(
        url_for("list_records", table=table)
    )


# ==========================================
# ОБРАБОТКА ОШИБОК
# ==========================================

@app.errorhandler(404)
def not_found(error):
    return (
        "<h2>Страница не найдена</h2>"
        "<p><a href='/'>Вернуться на главную</a></p>",
        404,
    )


# ==========================================
# ЗАПУСК
# ==========================================

if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True,
    )
