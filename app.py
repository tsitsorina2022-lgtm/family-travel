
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
    render_template_string,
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
        sql.Identifier(name)
        for name in names
    )


def sql_primary_key(names):
    return sql.SQL(" AND ").join(
        sql.SQL("{} = %s").format(
            sql.Identifier(name)
        )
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
# ОБРАБОТКА ОШИБОК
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
# HTML + CSS
# ==========================================

HTML = """
<!DOCTYPE html>
<html lang="ru">

<head>
<meta charset="UTF-8">

<meta name="viewport"
      content="width=device-width, initial-scale=1">

<title>Family Travel — Семейные путешествия</title>

<style>

/* ОСНОВНЫЕ СТИЛИ */

* {
    box-sizing: border-box;
}

body {
    margin: 0;
    font-family: Arial, sans-serif;
    font-size: 14px;
    color: #242424;
    background: #f5f5f5;
}

a {
    text-decoration: none;
}

button,
input,
select {
    font-family: inherit;
}

/* ШАПКА */

header {
    background: #1e1e22;
    padding: 20px 5%;
    color: white;
}

.header-inner {
    max-width: 1200px;
    margin: auto;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 20px;
}

.logo {
    font-size: 23px;
    font-weight: bold;
    color: white;
}

.logo span {
    color: #ffcc00;
}

.header-description {
    color: #aaaaaa;
    font-size: 12px;
}

/* НАВИГАЦИЯ */

nav {
    background: #29292e;
    padding: 10px 5%;
}

.nav-inner {
    max-width: 1200px;
    margin: auto;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 6px;
}

nav a {
    color: #eeeeee;
    font-size: 13px;
    display: inline-block;
    padding: 9px 12px;
    border-radius: 7px;
}

nav a:hover,
nav a.active {
    background: #414147;
    color: white;
}

/* ГЛАВНАЯ */

.hero {
    background: #1e1e22;
    color: white;
    padding: 45px 20px 65px;
    text-align: center;
}

.hero h1 {
    font-size: 34px;
    margin: 0 0 12px;
}

.hero p {
    color: #aaaaaa;
    font-size: 15px;
    margin-bottom: 35px;
}

/* КАТЕГОРИИ */

.categories {
    display: flex;
    justify-content: center;
    flex-wrap: wrap;
    gap: 22px;
    margin-bottom: 35px;
}

.category {
    color: white;
    text-align: center;
    font-size: 13px;
}

.category-icon {
    display: flex;
    justify-content: center;
    align-items: center;
    width: 65px;
    height: 60px;
    background: #33333a;
    border-radius: 12px;
    margin: 0 auto 10px;
    font-size: 25px;
}

.category:hover .category-icon {
    background: #45454d;
}

/* ПОИСК */

.search-box {
    max-width: 850px;
    margin: auto;
    display: flex;
    align-items: stretch;
    background: #34343a;
    border-radius: 35px;
    padding: 6px;
    gap: 8px;
}

.search-box input {
    flex: 1;
    min-width: 0;
    border: none;
    outline: none;
    background: transparent;
    color: white;
    font-size: 15px;
    padding: 15px 22px;
}

.search-box input::placeholder {
    color: #aaaaaa;
}

/* ЕДИНЫЙ СТИЛЬ КНОПОК */

.btn,
.search-button {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    background: #ffcc00;
    color: #171717;
    border: none;
    border-radius: 30px;
    padding: 12px 24px;
    min-height: 44px;
    font-size: 14px;
    font-weight: 600;
    text-decoration: none;
    cursor: pointer;
    transition: background 0.2s ease;
}

.btn:hover,
.search-button:hover {
    background: #f0b900;
    color: #171717;
}

.btn-edit {
    background: #ffcc00;
    color: #171717;
}

.btn-delete {
    background: #ffcc00;
    color: #a12a2a;
}

.btn-delete:hover {
    background: #f0b900;
    color: #a12a2a;
}

.btn-back {
    background: #eeeeee;
    color: #333333;
}

.btn-back:hover {
    background: #dddddd;
    color: #333333;
}

.actions .btn {
    padding: 9px 18px;
    min-height: 38px;
    font-size: 13px;
}

.actions {
    display: flex;
    gap: 10px;
    flex-wrap: wrap;
    align-items: center;
}

.actions form {
    margin: 0;
}

/* ОСНОВНОЕ СОДЕРЖИМОЕ */

main {
    max-width: 1200px;
    margin: 35px auto;
    padding: 0 20px;
}

h2 {
    font-size: 24px;
    margin: 0 0 22px;
}

h3 {
    font-size: 18px;
    margin: 0 0 12px;
}

.panel {
    background: white;
    border: 1px solid #e2e2e2;
    border-radius: 12px;
    padding: 23px;
    margin-bottom: 20px;
}

/* КАРТОЧКИ ПОЕЗДОК */

.trip-grid {
    display: grid;
    grid-template-columns:
        repeat(auto-fit, minmax(280px, 1fr));
    gap: 20px;
}

.trip-card {
    background: white;
    border: 1px solid #dddddd;
    border-radius: 12px;
    overflow: hidden;
}

.trip-image {
    height: 220px;
    color: white;
    padding: 25px;
    display: flex;
    flex-direction: column;
    justify-content: flex-end;
    background-color: #316e82;
    background-size: cover;
    background-position: center;
    background-repeat: no-repeat;
}

.trip-image.abkhazia {
    background-color: #477c6f;
}

.trip-image h3 {
    color: white;
    font-size: 23px;
    margin: 0;
    text-shadow: 0 2px 5px rgba(0, 0, 0, 0.6);
}

.trip-info {
    padding: 20px;
}

.trip-info p {
    color: #555555;
    margin: 0 0 12px;
}

.trip-info .btn {
    margin-top: 8px;
}

/* ТАБЛИЦЫ */

.page-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 15px;
    flex-wrap: wrap;
    margin-bottom: 22px;
}

.page-top h2 {
    margin: 0;
}

.table-wrap {
    width: 100%;
    overflow-x: auto;
}

table {
    width: 100%;
    border-collapse: collapse;
    background: white;
}

th,
td {
    border: 1px solid #dddddd;
    padding: 12px;
    text-align: left;
    white-space: nowrap;
}

th {
    background: #f1f1f1;
    font-weight: 600;
}

tbody tr:nth-child(even) {
    background: #fafafa;
}

tbody tr:hover {
    background: #f5f5f5;
}

/* ФОРМЫ */

.form-panel {
    max-width: 650px;
}

.field {
    margin-bottom: 18px;
}

label {
    display: block;
    margin-bottom: 7px;
    font-weight: 600;
}

.field input,
.field select {
    width: 100%;
    padding: 12px;
    border: 1px solid #bbbbbb;
    border-radius: 7px;
    font-size: 14px;
    background: white;
}

.field input:focus,
.field select:focus {
    outline: none;
    border-color: #e0b500;
    box-shadow: 0 0 0 3px #ffcc0030;
}

.form-actions {
    display: flex;
    gap: 10px;
    flex-wrap: wrap;
    margin-top: 22px;
}

/* ОШИБКИ */

.error {
    background: #ffeded;
    color: #a52c2c;
    border: 1px solid #f1cccc;
    border-radius: 8px;
    padding: 15px;
    margin-bottom: 20px;
}

/* ДЕТАЛИ ПОЕЗДКИ */

.detail-grid {
    display: grid;
    grid-template-columns:
        repeat(auto-fit, minmax(280px, 1fr));
    gap: 20px;
}

.detail-grid ul {
    padding-left: 20px;
}

.detail-grid li {
    margin-bottom: 12px;
}

.detail-grid small {
    display: block;
    color: #777777;
    margin-top: 4px;
}

/* МОБИЛЬНАЯ ВЕРСИЯ */

@media (max-width: 700px) {
    .header-description {
        display: none;
    }

    .hero {
        padding: 35px 15px 45px;
    }

    .hero h1 {
        font-size: 26px;
    }

    .categories {
        gap: 12px;
    }

    .category-icon {
        width: 54px;
        height: 52px;
    }

    .search-box {
        flex-direction: column;
        border-radius: 15px;
    }

    .search-button {
        width: 100%;
    }

    main {
        margin: 22px auto;
        padding: 0 12px;
    }

    .panel {
        padding: 15px;
    }

    .page-top {
        align-items: flex-start;
    }
}

</style>
</head>

<body>

<!-- ШАПКА -->

<header>
    <div class="header-inner">
        <a href="{{ url_for('home') }}" class="logo">
            <span>●</span> Family Travel
        </a>

        <div class="header-description">
            Планирование семейных поездок
        </div>
    </div>
</header>

<!-- НАВИГАЦИЯ -->

<nav>
    <div class="nav-inner">

        <a href="{{ url_for('home') }}"
           class="{{ 'active' if page == 'home' else '' }}">
            Главная
        </a>

        {% for name, config in tables.items() %}
        <a href="{{ url_for('list_records', table=name) }}"
           class="{{ 'active' if current_table == name else '' }}">
            {{ config.title }}
        </a>
        {% endfor %}

    </div>
</nav>

<!-- ГЛАВНАЯ СТРАНИЦА -->

{% if page == "home" %}

<section class="hero">

    <h1>Планируем путешествия вместе</h1>

    <p>
        Поездки, участники и интересные места
        в одном приложении
    </p>

    <div class="categories">

        <a href="{{ url_for('list_records', table='trips') }}"
           class="category">
            <span class="category-icon">✈</span>
            Поездки
        </a>

        <a href="{{ url_for('list_records', table='users') }}"
           class="category">
            <span class="category-icon">♙</span>
            Участники
        </a>

        <a href="{{ url_for('list_records', table='places') }}"
           class="category">
            <span class="category-icon">⌖</span>
            Места
        </a>

        <a href="{{ url_for('list_records', table='lodgings') }}"
           class="category">
            <span class="category-icon">▣</span>
            Гостиницы
        </a>

        <a href="{{ url_for('list_records', table='eateries') }}"
           class="category">
            <span class="category-icon">☕</span>
            Питание
        </a>

    </div>

    <form class="search-box"
          method="GET"
          action="{{ url_for('home') }}">

        <input
            type="search"
            name="q"
            value="{{ search }}"
            placeholder="Найти поездку или место..."
            aria-label="Поиск поездок и мест">

        <button type="submit" class="search-button">
            Найти
        </button>

    </form>

</section>

<main>

    {% if search %}
        <h2>Результаты поиска: {{ search }}</h2>
    {% else %}
        <h2>Наши семейные поездки</h2>
    {% endif %}

    <div class="trip-grid">

        {% for trip in trips %}

        <div class="trip-card">

            <!-- ФОТОГРАФИИ СОЧИ И АБХАЗИИ -->

            {% set is_abkhazia = 'Абхаз' in trip.title %}

            <div
                class="trip-image
                {{ 'abkhazia' if is_abkhazia else '' }}"
                style="
                    background-image:
                        linear-gradient(
                            rgba(0, 0, 0, 0.10),
                            rgba(0, 0, 0, 0.65)
                        ),
                        url('{{ url_for(
                            'static',
                            filename='images/abkhazia.png'
                            if is_abkhazia
                            else 'images/sochi.png'
                        ) }}');
                ">

                <h3>{{ trip.title }}</h3>

            </div>

            <div class="trip-info">

                <p>
                    Даты:
                    {{ format_display(trip.starts_on) }}
                    —
                    {{ format_display(trip.ends_on) }}
                </p>

                <p>
                    Участников: {{ trip.members }}
                </p>

                <a class="btn"
                   href="{{ url_for(
                       'trip_detail',
                       trip_id=trip.id
                   ) }}">
                    Подробнее о поездке
                </a>

            </div>

        </div>

        {% else %}
        <div class="panel">
            Поездки не найдены.
        </div>
        {% endfor %}

    </div>

    {% if search %}
    <div class="panel" style="margin-top:22px">

        <h3>Найденные места</h3>

        {% for place in places %}
        <p>
            <b>{{ place.name }}</b>
            — {{ place.city }}
        </p>
        {% else %}
        <p>Места не найдены.</p>
        {% endfor %}

    </div>
    {% endif %}

</main>

<!-- ДЕТАЛЬНАЯ СТРАНИЦА ПОЕЗДКИ -->

{% elif page == "detail" %}

<main>

    <a class="btn btn-back"
       href="{{ url_for('home') }}">
        Назад к поездкам
    </a>

    <div class="panel" style="margin-top:22px">

        <h2>{{ trip.title }}</h2>

        <p>
            {{ format_display(trip.starts_on) }}
            —
            {{ format_display(trip.ends_on) }}
        </p>

    </div>

    <div class="detail-grid">

        <div class="panel">
            <h3>Участники поездки</h3>

            <ul>
                {% for person in members %}
                <li>
                    {{ person.name }}
                    <small>{{ person.role }}</small>
                </li>
                {% else %}
                <li>Участники не добавлены</li>
                {% endfor %}
            </ul>
        </div>

        <div class="panel">
            <h3>Места посещения</h3>

            <ul>
                {% for visit in visits %}
                <li>
                    {{ visit.name }}
                    <small>
                        {{ format_display(visit.visited_on) }}
                        — {{ visit.city }}
                    </small>
                </li>
                {% else %}
                <li>Места не добавлены</li>
                {% endfor %}
            </ul>
        </div>

        <div class="panel">
            <h3>Проживание</h3>

            <ul>
                {% for stay in stays %}
                <li>
                    {{ stay.name }}

                    <small>
                        Заезд:
                        {{ format_display(stay.check_in) }}
                    </small>

                    <small>
                        Выезд:
                        {{ format_display(stay.check_out) }}
                    </small>
                </li>
                {% else %}
                <li>Проживание не запланировано</li>
                {% endfor %}
            </ul>
        </div>

        <div class="panel">
            <h3>Питание</h3>

            <ul>
                {% for meal in meals %}
                <li>
                    {{ meal.name }}
                    <small>
                        {{ format_display(meal.eaten_on) }}
                        — {{ meal.meal_type }}
                    </small>
                </li>
                {% else %}
                <li>Питание не запланировано</li>
                {% endfor %}
            </ul>
        </div>

    </div>

</main>

<!-- ПРОСМОТР ТАБЛИЦЫ -->

{% elif page == "list" %}

<main>

    <div class="page-top">

        <h2>{{ config.title }}</h2>

        <a class="btn"
           href="{{ url_for(
               'add_record',
               table=current_table
           ) }}">
            + Добавить запись
        </a>

    </div>

    {% if error %}
    <div class="error">
        {{ error }}
    </div>
    {% endif %}

    <div class="panel">

        <div class="table-wrap">

            <table>

                <thead>
                    <tr>
                        {% for name, field in config.fields.items() %}
                        <th>{{ field[0] }}</th>
                        {% endfor %}

                        <th>Действия</th>
                    </tr>
                </thead>

                <tbody>

                    {% for record in records %}

                    <tr>

                        {% for name, field in config.fields.items() %}

                        <td>
                            {% if field[1].startswith('fk:') %}

                                {{ display_maps.get(
                                    field[1].split(':')[1], {}
                                ).get(
                                    record[name]|string,
                                    record[name]
                                ) }}

                            {% else %}

                                {{ format_display(record[name]) }}

                            {% endif %}
                        </td>

                        {% endfor %}

                        <td>
                            <div class="actions">

                                <a class="btn btn-edit"
                                   href="{{ url_for(
                                       'edit_record',
                                       table=current_table,
                                       pk=get_primary_values(
                                           record,
                                           config
                                       )
                                   ) }}">
                                    Изменить
                                </a>

                                <form
                                    method="POST"
                                    action="{{ url_for(
                                        'delete_record',
                                        table=current_table,
                                        pk=get_primary_values(
                                            record,
                                            config
                                        )
                                    ) }}"
                                    onsubmit="return confirm(
                                        'Вы действительно хотите удалить запись?'
                                    )">

                                    <input
                                        type="hidden"
                                        name="csrf"
                                        value="{{ csrf_token }}">

                                    <button
                                        type="submit"
                                        class="btn btn-delete">
                                        Удалить
                                    </button>
                                </form>

                            </div>
                        </td>

                    </tr>

                    {% else %}

                    <tr>
                        <td colspan="{{ config.fields|length + 1 }}">
                            Нет записей
                        </td>
                    </tr>

                    {% endfor %}

                </tbody>

            </table>

        </div>

    </div>

</main>

<!-- ФОРМА ДОБАВЛЕНИЯ И РЕДАКТИРОВАНИЯ -->

{% elif page == "form" %}

<main>

    <h2>{{ heading }}</h2>

    <div class="panel form-panel">

        {% if error %}
        <div class="error">
            {{ error }}
        </div>
        {% endif %}

        <form method="POST">

            <input
                type="hidden"
                name="csrf"
                value="{{ csrf_token }}">

            {% for name, field in config.fields.items() %}

            {% if field[1] != "auto" %}

            <div class="field">

                <label for="{{ name }}">
                    {{ field[0] }}
                </label>

                {% if field[1].startswith("fk:") %}

                    {% set ref = field[1].split(":")[1] %}

                    <select
                        name="{{ name }}"
                        id="{{ name }}"
                        required>

                        <option value="">
                            Выберите значение
                        </option>

                        {% for option in options[ref] %}

                        <option
                            value="{{ option.id }}"
                            {% if values.get(name, '')|string
                                == option.id|string %}
                                selected
                            {% endif %}>
                            {{ option.label }}
                        </option>

                        {% endfor %}

                    </select>

                {% elif field[1].startswith("choice:") %}

                    <select
                        name="{{ name }}"
                        id="{{ name }}"
                        required>

                        <option value="">
                            Выберите значение
                        </option>

                        {% for option in field[1][7:].split(",") %}

                        <option
                            value="{{ option }}"
                            {% if values.get(name) == option %}
                                selected
                            {% endif %}>
                            {{ option }}
                        </option>

                        {% endfor %}

                    </select>

                {% else %}

                    <input
                        type="{{ field[1] }}"
                        name="{{ name }}"
                        id="{{ name }}"
                        value="{{ values.get(name, '') }}"
                        required>

                {% endif %}

            </div>

            {% endif %}
            {% endfor %}

            <div class="form-actions">

                <button
                    class="btn"
                    type="submit">
                    Сохранить
                </button>

                <a class="btn btn-back"
                   href="{{ url_for(
                       'list_records',
                       table=current_table
                   ) }}">
                    Отмена
                </a>

            </div>

        </form>

    </div>

</main>

{% endif %}

</body>
</html>
"""


# ==========================================
# ОТОБРАЖЕНИЕ СТРАНИЦ
# ==========================================

def render_page(**context):
    context.setdefault("current_table", "")
    context.setdefault("error", None)

    return render_template_string(
        HTML,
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
                        f"%{search}%"
                    )
                )
                places = cursor.fetchall()

    return render_page(
        page="home",
        search=search,
        trips=trips,
        places=places
    )


# ==========================================
# ДЕТАЛЬНАЯ СТРАНИЦА ПОЕЗДКИ
# ==========================================

@app.route("/trip/<int:trip_id>")
def trip_detail(trip_id):
    with get_db() as conn:
        with conn.cursor() as cursor:

            # Информация о поездке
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

            # Участники поездки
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

            # Места посещения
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
                ORDER BY
                    v.visited_on,
                    p.name
                """,
                (trip_id,)
            )
            visits = cursor.fetchall()

            # Проживание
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

            # Питание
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
        meals=meals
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
        sql_columns(config["pk"])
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
        error=error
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
                sql.Placeholder()
                for _ in names
            )

            query = sql.SQL(
                "INSERT INTO {} ({}) VALUES ({})"
            ).format(
                sql.Identifier(table),
                sql_columns(names),
                placeholders
            )

            try:
                with get_db() as conn:
                    with conn.cursor() as cursor:
                        cursor.execute(
                            query,
                            [values[name] for name in names]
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
        error=error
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
                sql_primary_key(config["pk"])
            )

            parameters = (
                [values[name] for name in names]
                + keys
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
        error=error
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
        sql_primary_key(config["pk"])
    )

    try:
        with get_db() as conn:
            with conn.cursor() as cursor:
                cursor.execute(query, keys)

    except psycopg.Error as error_db:
        return show_table(
            table,
            error=database_error(error_db)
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
        404
    )


# ==========================================
# ЗАПУСК
# ==========================================

if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
