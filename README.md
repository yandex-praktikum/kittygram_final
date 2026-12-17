# Kittygram

Kittygram позволяет публиковать карточки котов, фотографии и достижения. React и Django REST Framework работают за Nginx, данные хранятся в PostgreSQL.

## Локальный запуск

Нужен Docker с Linux-контейнерами и командой `docker compose`. В Windows запустите Docker Desktop. Если команды нет в PATH, откройте новый терминал или добавьте в PATH текущей сессии каталог `resources\bin` установленного Docker Desktop.

Создайте `.env` из `.env.example`. В новом файле задайте случайные непустые значения `POSTGRES_PASSWORD` и `SECRET_KEY`. Остальные значения подходят для localhost. Если `.env` уже существует, сохраните его для доступа к действующей базе.

```powershell
if (-not (Test-Path -LiteralPath .env)) {
    Copy-Item -LiteralPath .env.example -Destination .env
}
# Заполните POSTGRES_PASSWORD и SECRET_KEY в .env перед запуском.
docker compose config --quiet
docker compose up -d --build
docker compose ps -a
```

Откройте [Kittygram](http://localhost:9000/) и [админку](http://localhost:9000/admin/). Дополнительный вход доступен по адресу [/kittygram](http://localhost:9000/kittygram). Порт по умолчанию — 9000. При конфликте задайте свободный порт через `KITTYGRAM_PORT` в `.env`.

Сервис `frontend` завершает работу с кодом 0 после переноса готовой сборки в том `static`. Бэкенд запускается после готовности БД, выполняет миграции и собирает статику админки. Nginx раздаёт приложение, статику и фото и проксирует API и админку.

| Том | Содержимое |
|---|---|
| `pg_data` | База данных PostgreSQL |
| `static` | Сборка React и статика Django в отдельных каталогах |
| `media` | Загруженные фотографии |

Создайте администратора интерактивно при необходимости. Для остановки приложения используйте `docker compose down`. Данные в именованных томах сохраняются при обычной остановке.

```powershell
docker compose exec backend python manage.py createsuperuser
docker compose logs --tail 80 db backend frontend gateway
```

## Локальные проверки

```powershell
docker compose exec -T backend python -m pip check
docker compose exec -T backend python -m ruff check .
docker compose exec -T backend python manage.py check
docker compose exec -T backend python manage.py makemigrations --check --dry-run
docker compose exec -T backend python manage.py migrate --check
docker compose exec -T backend python manage.py test cats --verbosity 2
docker compose run --rm --no-deps -e CI=true frontend npm test -- --watchAll=false --runInBand
docker compose exec -T gateway nginx -t
python deploy/check-local.py http://localhost:9000
```

Последняя команда использует только стандартную библиотеку Python. Она проверяет HTML, JS, маршруты React, админку, ответы API и обработку отсутствующих файлов.

Предоставленный корневой pytest включает восемь проверок файлов и шесть внешних проверок. Пока инфраструктура не выдана, выполните семь независимых проверок файлов.

```powershell
$repoPath = (Get-Location).Path
docker compose run --rm --no-deps -v "${repoPath}:/workspace:ro" -w /workspace backend python -m pytest tests/test_files.py -k "not edu_provisioning_id"
```

## CI/CD и сервер

Workflow запускает проверки Django, React и Compose для pull request и пушей в `main`. Публикация, SSH-развёртывание и Telegram включаются только при пуше в `main` после установки переменной репозитория `ENABLE_RELEASE=true`. Изменения workflow копируйте из `.github/workflows/main.yml` в корневой `kittygram_workflow.yml`.

Для полной сдачи заполните пять полей `tests.yml` выданными значениями. Оба проекта должны отвечать по HTTPS с одного IP. Нужны три публичных репозитория Docker Hub `kittygram_backend`, `kittygram_frontend` и `kittygram_gateway`. Релиз использует полный SHA коммита как тег у всех трёх образов.

| Место | Настройки |
|---|---|
| Переменные репозитория GitHub | `DOCKERHUB_USERNAME`, `ENABLE_RELEASE`, при необходимости `DEPLOY_PLATFORM` |
| Секреты репозитория GitHub | `DOCKERHUB_TOKEN` |
| Переменные среды GitHub `production` | `SSH_HOST`, `SSH_USER`, при необходимости `SSH_PORT` |
| Секреты среды `production` | `SSH_PRIVATE_KEY`, `SSH_KNOWN_HOSTS`, `TELEGRAM_TOKEN`, `TELEGRAM_CHAT_ID` |

1. На сервере подготовьте Linux Docker, Compose, `curl`, пользователя развёртывания с доступом к Docker и каталог `~/kittygram`. Передайте проверенную запись серверного ключа в `SSH_KNOWN_HOSTS`. Для отдельного ключа автоматизации используйте формат, подходящий для входа в пакетном режиме.
2. Создайте на сервере `~/kittygram/.env` по шаблону с правами `600`. Задайте новые ключ и пароль, `DEBUG=False`, `TRUST_PROXY_HTTPS=True`, домен и при необходимости IP в `ALLOWED_HOSTS`. Включите в список хостов `127.0.0.1` для проверки готовности. Укажите HTTPS-адрес в `CSRF_TRUSTED_ORIGINS`.
3. Настройте внешний Nginx по `deploy/nginx.conf.example` после уточнения домена, IP и сертификата. Сохраните действующий виртуальный хост Taski. Для доступа по IP проверьте, что его корневые пути можно направить в Kittygram. Сначала выполните `nginx -t`, затем примените конфигурацию и проверьте оба сайта.
4. Заполните `tests.yml` простыми строками UTF-8 без BOM. Активируйте выпуск только после подготовки сервера, GitHub и Docker Hub. Последовательность выпуска включает публикацию, SSH-развёртывание, полный pytest и уведомление в Telegram.

Каждый выпуск сохраняет Compose и параметры тега в каталоге `~/kittygram`. Скрипт `deploy/release.sh` записывает локально проверенный SHA в `current-release` и сохраняет прежний в `previous-release`. Проверка снаружи выполняется в том же задании GitHub Actions. После первого выпуска запустите полный набор из корня проекта.

```powershell
$repoPath = (Get-Location).Path
docker compose run --rm --no-deps -v "${repoPath}:/workspace:ro" -w /workspace backend python -m pytest
```

### Восстановление версии

Перед обновлением действующего сервера сохраните дамп PostgreSQL и копию медиа. При сбое найдите последний рабочий SHA. Если проверка шлюза завершилась ошибкой, указатель `current-release` всё ещё содержит прежнюю версию. Если сбой произошёл при внешней проверке, проверьте `previous-release`. Для совместимой схемы БД активируйте выбранный ранее опубликованный SHA с тем же серверным Compose-проектом.

```bash
cd "$HOME/kittygram"
tag=$(cat previous-release)
docker compose -p kittygram --env-file .env --env-file "release-$tag.env" \
  -f "compose-$tag.yml" up -d
```

Перед выполнением проверьте значение `previous-release` или укажите выбранный рабочий SHA в `tag`. После запуска проверьте оба сайта, API, статику и изображения. Приведите указатель `current-release` в соответствие с проверенной версией. Если схема базы несовместима, сначала проверьте восстановление копии на отдельном стенде.
