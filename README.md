# 2026-VK-EDU-Web-12-Goloshchapov-R

Учебный проект курса VK Education Web.

- **ДЗ1** — статическая верстка сайта вопросов и ответов (AskRoman) без бэкенда: папка `public/`.
- **ДЗ2** — тот же сайт на Django: views, маршрутизация, шаблонизация, пагинация, окружение для запуска (venv и Docker).
- **ДЗ3** — модели базы данных, Django Admin, генерация тестовых данных и отображение вопросов и ответов из базы данных.
- **ДЗ4** — авторизация и регистрация на встроенной системе Django, формы ModelForm, редактирование профиля и аватара, AJAX-оценки и выбор правильного ответа.
- **ДЗ5** — Redis-кэширование, Celery/Celery Beat, real-time ответы через Centrifugo, email-уведомления через Maildev и полнотекстовый поиск PostgreSQL.

## Запуск проекта (ДЗ2–ДЗ4, Django)

Для этого способа нужны Docker и Docker Compose. Локально устанавливать Python и PostgreSQL не требуется.

1. Создай Docker-конфигурацию окружения:

   ```bash
   cp .env.docker.example .env.docker
   ```

   Если `.env.docker` уже существует, не перезаписывай его: перенеси в него недостающие переменные из `.env.docker.example`.

2. Запусти контейнеры:

   ```bash
   docker compose up --build
   ```

   Docker Compose запустит PostgreSQL, Redis, Centrifugo и Maildev, затем Django, Celery worker и Celery Beat. Контейнер web дождётся готовности PostgreSQL и Redis, применит миграции и запустит сервер. Для Django адрес базы данных внутри Docker-сети — `db`, он задаётся в `docker-compose.yml`.

3. Открой http://127.0.0.1:8000/.

Дополнительные сервисы:
- Django: http://127.0.0.1:8000/
- Maildev (просмотр перехваченных писем): http://127.0.0.1:1080/
- Centrifugo: WebSocket доступен на `ws://127.0.0.1:8001/connection/websocket`.

Для остановки контейнеров нажми `Ctrl+C`, затем выполни:

```bash
docker compose down
```

Для остановки контейнеров с удалением данных PostgreSQL и загруженных файлов:

```bash
docker compose down -v
```

Команда с `-v` удаляет тома, поэтому данные базы и файлы из `media/` будут потеряны.

Код проекта смонтирован в контейнер как volume — изменения файлов на хосте сразу видны внутри контейнера. Данные PostgreSQL и загруженные файлы хранятся в отдельных именованных томах.

## Переменные окружения

Все переменные перечислены в `.env.example`.

| Переменная | Назначение |
|---|---|
| `DJANGO_SECRET_KEY` | Секретный ключ Django |
| `DJANGO_DEBUG` | Режим отладки (`True`/`False`) |
| `DJANGO_ALLOWED_HOSTS` | Список разрешённых хостов через запятую |
| `DB_ENGINE` | Backend базы данных Django |
| `DB_NAME` | Имя базы данных |
| `DB_USER` | Пользователь базы данных |
| `DB_PASSWORD` | Пароль пользователя базы данных |
| `DB_HOST` | Адрес базы данных: `localhost` локально, `db` в Docker |
| `DB_PORT` | Порт базы данных |
| `POSTGRES_DB` | Имя базы данных в контейнере PostgreSQL |
| `POSTGRES_USER` | Пользователь PostgreSQL в Docker |
| `POSTGRES_PASSWORD` | Пароль пользователя PostgreSQL в Docker |
| `REDIS_*` | Адрес Redis и номера отдельных баз для cache, broker, beat и результатов |
| `CENTRIFUGO_*` | URL сервера, API key, секрет подписи токенов и срок их действия |
| `EMAIL_*`, `DEFAULT_FROM_EMAIL` | Настройки SMTP; в Docker используется Maildev |
| `PUBLIC_BASE_URL` | Публичный адрес сайта для ссылок в email |

`.env.local` используется для локального запуска, `.env.docker` — для Docker Compose. Эти файлы не коммитятся в Git. В репозитории хранится `.env.example` без реальных секретов.

## Страницы и маршруты (Django, ДЗ2–ДЗ4)

| URL | Шаблон | Описание |
|---|---|---|
| `/` | `questions/index.html` | Список новых вопросов |
| `/hot/` | `questions/hot.html` | Список популярных вопросов |
| `/tag/<tag_name>/` | `questions/tag.html` | Список вопросов по тегу |
| `/question/<id>/` | `questions/question.html` | Страница одного вопроса со списком ответов |
| `/ask/` | `questions/ask.html` | Форма добавления вопроса |
| `/login/` | `core/login.html` | Форма входа |
| `/signup/` | `core/signup.html` | Форма регистрации |
| `/profile/` | `core/profile.html` | Форма редактирования профиля и загрузки аватара |
| `/logout/` | — | Выход из аккаунта через POST с возвратом на текущую страницу |
| `/question/<id>/vote/` | JSON | AJAX-оценка вопроса (`value=up/down`, POST) |
| `/answer/<id>/vote/` | JSON | AJAX-оценка ответа (`value=up/down`, POST) |
| `/question/<id>/correct/` | JSON | AJAX-выбор правильного ответа (`answer_id`, POST) |
| `/search/suggestions/?q=...` | JSON | Полнотекстовые поисковые подсказки |
| `/centrifugo/token/` | JSON | Короткоживущий connection token для Centrifugo |

Списки новых и популярных вопросов, вопросы по тегу и отдельный вопрос получают данные из базы данных. Для отсутствующих объектов возвращается 404. Для пустой базы предусмотрены сообщения об отсутствии вопросов и ответов.


## Авторизация, формы и AJAX (ДЗ4)

Для пользователей используется встроенная модель `django.contrib.auth.models.User`. Для каждого пользователя создаётся связанный `Profile` с никнеймом и аватаром.

- Вход поддерживает безопасный параметр `next`: перенаправления на внешние адреса запрещены.
- Регистрация проверяет пароль через `AUTH_PASSWORD_VALIDATORS`.
- Редактирование профиля доступно только авторизованному пользователю.
- Аватары сохраняются в `MEDIA_ROOT/avatars/`, имеют случайные имена; разрешены JPG, JPEG, PNG и WEBP размером до 2 МБ.
- Вопросы и ответы создаются через `ModelForm`; ошибки валидации отображаются в форме.
- Лайки и дизлайки вопросов и ответов, а также выбор правильного ответа отправляются через AJAX и возвращают JSON.
- Выбрать правильный ответ может только автор вопроса. На уровне базы данных допускается не более одного правильного ответа на вопрос.
- AJAX-запросы передают CSRF-токен; ошибки авторизации, валидации и CSRF обрабатываются отдельно.

После добавления новых миграций Docker Compose применяет их при запуске контейнера `web` автоматически. При ручном запуске миграции выполняются командой:

```bash
docker compose exec web python manage.py migrate
```

## Наполнение тестовыми данными (ДЗ3)

Для генерации тестовых данных используется Django management command:

```bash
python manage.py fill_db [ratio]
```

Параметр `ratio` задаёт количество записей:

- пользователей — `ratio`;
- вопросов — `ratio * 10`;
- ответов — `ratio * 100`;
- тегов — `ratio`;
- оценок — `ratio * 200`.

Для небольшой проверки можно выполнить:

```bash
docker compose exec web python manage.py fill_db 10
```

Для объёма данных из задания:

```bash
docker compose exec web python manage.py fill_db 10000
```

Для генерации используется Faker. Записи создаются пакетами через `bulk_create`, без отдельного `save()` для каждой записи. Команда рассчитана на запуск на пустой базе. Повторно запустить её с тем же `ratio` нельзя, если соответствующие тестовые пользователи или теги уже существуют.

### Административная панель

Создай суперпользователя:

```bash
python manage.py createsuperuser
```

В Docker это можно сделать отдельной командой:

```bash
docker compose exec web python manage.py createsuperuser
```

После запуска сервера административная панель доступна по адресу http://127.0.0.1:8000/admin/.

В админке доступны пользователи, профили, вопросы, ответы, теги и оценки. На странице пользователя отображается Inline профиля, на странице вопроса — Inline ответов.

## Статическая верстка (ДЗ1)

Чистые HTML-файлы без шаблонизатора находятся в папке `public/`. Их можно открывать напрямую в браузере, например `public/index.html`. Для просмотра статической верстки запуск Django и базы данных не требуется.

## Структура проекта

```text
AskRoman/              — настройки Django-проекта (settings.py, urls.py)
core/                  — приложение: формы, вход, регистрация, профиль и аватары
questions/             — приложение: вопросы, ответы, ModelForm, AJAX-оценки и пагинация
static/                — исходная статика (css/js/img)
staticfiles/           — результат collectstatic
media/                 — загруженные пользователями файлы
public/                — статическая верстка ДЗ1
requirements.txt       — зависимости Python
.env.example           — пример переменных окружения
Dockerfile             — образ для запуска Django-приложения
docker-compose.yml     — запуск Django и PostgreSQL через Docker Compose
```


## Дополнительные функции (ДЗ5)

- Redis используется как Django cache и Celery broker. Для cache, broker, расписания Celery Beat и результатов задач назначены отдельные Redis DB.
- Celery worker выполняет пересчёт популярных тегов (10 тегов по числу вопросов за последние 90 дней) и лучших пользователей (суммарный рейтинг их вопросов и ответов, созданных за последние 7 дней). Celery Beat запускает пересчёт каждые 15 минут. При отсутствии значения в кэше sidebar получает данные из БД и заполняет кэш.
- На странице вопроса браузер подключается к публичному namespace Centrifugo `question`. Новые ответы публикуются отдельной Celery-задачей. На первой странице ответ появляется без перезагрузки; на остальных страницах выводится уведомление.
- При появлении ответа отдельная Celery-задача отправляет письмо автору вопроса. В локальной среде SMTP перехватывает Maildev; письма доступны в веб-интерфейсе http://127.0.0.1:1080/.
- Поиск выполняется PostgreSQL Full Text Search по заголовку и тексту вопроса. Для поиска создан GIN-индекс с русской конфигурацией. Подсказки появляются в выпадающем списке; запросы отправляются с debounce 300 мс и отменой устаревших запросов.

Полезные команды:

```bash
# Запуск всех сервисов
docker compose up --build

# Состояние сервисов
docker compose ps

# Логи Celery worker / Celery Beat
docker compose logs -f celery
docker compose logs -f celerybeat

# Проверка миграций
docker compose exec web python manage.py migrate --check

# Проверка Django
docker compose exec web python manage.py check
```


## ДЗ6 — Gunicorn, WSGI и Nginx

### Запуск

Для запуска проекта с конфигурацией ДЗ6:

```bash
docker compose up --build -d
```

Основные адреса:

- Django через Gunicorn (2 workers): `http://localhost:8000`
- Nginx (основной вход в приложение): `http://localhost/`
- Статический файл через Nginx: `http://localhost/sample.html`
- Независимое WSGI-приложение (без Django): `http://localhost:8081/`
- Проверка GET-параметров WSGI: `http://localhost:8081/?name=Roman&course=web`
- Nginx proxy к WSGI: `http://localhost/bench/dynamic?name=Roman`
- Кэшируемый endpoint: `http://localhost/bench/cache`

POST-параметры standalone WSGI можно проверить командой:

```bash
curl -X POST -d 'name=Roman&task=6' http://localhost:8081/
```

Проверить отдачу статики Nginx:

```bash
curl -I http://localhost/sample.html
```

Проверить proxy cache (при первом запросе может быть MISS или EXPIRED, при повторном — HIT):

```bash
curl -i http://localhost/bench/cache
curl -i http://localhost/bench/cache
```

### Apache Benchmark

Для тестирования используется Apache Benchmark (`ab`). В Ubuntu утилита устанавливается командой:

```bash
sudo apt install apache2-utils
```

Тесты выполняются с 1000 запросами и concurrency 10:

```bash
# 1. Static file via Nginx
ab -n 1000 -c 10 http://localhost/sample.html

# 2. Static file via standalone Gunicorn
ab -n 1000 -c 10 http://localhost:8081/static-sample

# 3. Dynamic response directly through Gunicorn
ab -n 1000 -c 10 http://localhost:8081/

# 4. Dynamic response through Nginx proxy
ab -n 1000 -c 10 http://localhost/bench/dynamic

# 5. Dynamic response through Nginx proxy_cache
ab -n 1000 -c 10 http://localhost/bench/cache
```

Результаты тестов сохраняются в папке `results/`.

### Результаты тестирования

| Тест | Requests/sec | Time per request (ms) | Failed requests |
|---|---:|---:|---:|
| Nginx — Static | 5984.91 | 1.671 | 0 |
| Gunicorn — Static | 3046.54 | 3.282 | 0 |
| Gunicorn — Dynamic | 2946.25 | 3.394 | 0 |
| Nginx Proxy — Dynamic | 2697.72 | 3.707 | 0 |
| Nginx Proxy + Cache | 5388.74 | 1.856 | 0 |

### Анализ

Nginx показал примерно в 1,96 раза более высокую пропускную способность при отдаче статического файла по сравнению с Gunicorn. Проксирование динамических запросов через Nginx добавило небольшие накладные расходы относительно прямого обращения к standalone WSGI через Gunicorn.

Использование `proxy_cache` повысило пропускную способность примерно в 2 раза по сравнению с проксированием без кэширования. Во всех пяти тестах выполнено по 1000 запросов без ошибок.

### Конфигурация ДЗ6

- `gunicorn.conf.py` — конфигурация запуска Django WSGI с двумя воркерами;
- `benchmark_wsgi.py` — standalone WSGI-приложение, обрабатывающее GET и POST параметры;
- `nginx/nginx.conf` — настройка статических файлов, uploads, gzip, browser cache, upstream, proxy и `proxy_cache`;
- `results/` — результаты тестирования Apache Benchmark.