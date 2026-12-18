# CI/CD для CloudCalc

## Результаты для сдачи

| Проверка | Ссылка |
|---|---|
| Статический анализ, тесты с PostgreSQL и сборка | [GitHub Actions № 1](https://github.com/haphop228/spbu_cloud_hpc_2026/actions/runs/50266518321) |
| Полный запуск с публикацией и проверкой тегов | [GitHub Actions № 2](https://github.com/haphop228/spbu_cloud_hpc_2026/actions/runs/50267375239) |
| Исходный код опубликованной версии | [Коммит `d7dc3c2`](https://github.com/haphop228/spbu_cloud_hpc_2026/tree/d7dc3c2ad5aae18471b1cf9782856591d81c565f/hw_6) |
| Публичные образы | [Docker Hub](https://hub.docker.com/r/haphop228/spbu-cloudcalc-2026/tags) |

Оба запуска выполнены в GitHub Actions. Для GitLab сохранены [корневой файл](https://github.com/haphop228/spbu_cloud_hpc_2026/blob/main/.gitlab-ci.yml) и [самостоятельная конфигурация ДЗ 6](.gitlab-ci.yml).

## GitHub Actions

[Запуски](https://github.com/haphop228/spbu_cloud_hpc_2026/actions/workflows/cloudcalc.yml) · [Файл workflow](https://github.com/haphop228/spbu_cloud_hpc_2026/blob/main/.github/workflows/cloudcalc.yml) · [Образы в Docker Hub](https://hub.docker.com/r/haphop228/spbu-cloudcalc-2026/tags)

GitHub Actions проверяет изменения в `hw_6` и файле workflow при отправке в `main` и создании или обновлении pull request. Правки только в Markdown не запускают сборку.

1. Ruff проверяет стиль кода. pytest запускает тесты на временной базе PostgreSQL 16 и измеряет покрытие.
2. Docker Buildx собирает два OCI-архива для Linux на AMD64 и ARM64. Пайплайн проверяет наличие обеих архитектур в каждом архиве.
3. Skopeo загружает вариант AMD64 из каждого архива в Docker. [Проверка](check.py) сохраняет сумму 0,1 и 0,2, пересоздаёт оба контейнера и находит ту же запись в истории.
4. При ручном запуске из `main` [скрипт публикации](publish.sh) отправляет в Docker Hub эти же архивы для обеих архитектур. Он сравнивает digest каждого тега с SHA коммита и соответствующего текущего тега. При несовпадении пайплайн завершается ошибкой.

Для нового выпуска выберите **Actions → CloudCalc CI/CD → Run workflow → main → Run workflow**. Все проверки выполнятся заново. Только шаг публикации получает секрет `DOCKERHUB_TOKEN` из **Settings → Secrets and variables → Actions**. Используйте [токен Docker Hub](https://docs.docker.com/security/access-tokens/personal-access-tokens/) с правами Repo Read & Write. После истечения срока действия обновите секрет перед новым выпуском. Для скачивания образов он не нужен.

Чтобы проверить именно сборку № 2, выполните команды в папке `hw_6` при запущенном Docker с Compose.

```sh
(
  export COMPOSE_FILE=compose.yaml:compose.hub.yaml
  export CLOUDCALC_TAG=d7dc3c2ad5aae18471b1cf9782856591d81c565f
  docker compose pull && python3 check.py --no-build && docker compose down
)
```

Проверка добавит запись в историю и пересоздаст контейнеры. Том с данными сохранится. Для запуска текущей версии используйте [команды из README](README.md#запуск-опубликованных-образов).

## GitLab CI/CD

[Конфигурация](.gitlab-ci.yml) выполняет четыре этапа. Публикация запускается только в основной ветке после успешных проверок. В проекте с Docker Hub защитите основную ветку и настройте обе переменные до запуска.

| Этап | Результат |
|---|---|
| `lint` | Ruff проверяет код и форматирование в `app` и `tests`. |
| `test` | pytest использует временную PostgreSQL. GitLab получает отчёт JUnit и покрытие Cobertura. |
| `build` | BuildKit собирает [приложение](Dockerfile) и [базу](db/Dockerfile) в два OCI-архива. GitLab передаёт их следующему заданию. |
| `publish` | [Скрипт](publish.sh) отправляет образы через Skopeo и проверяет, что для каждого образа теги с SHA и текущей версией имеют одинаковый digest. |

### Запуск в GitLab

1. Поместите содержимое этой папки в корень проекта GitLab, включая скрытые `.gitlab-ci.yml` и `.dockerignore`. Тогда `CLOUDCALC_DIR=.`. Для запуска из общего репозитория корневой файл [подключает конфигурацию](https://docs.gitlab.com/ci/yaml/includes/) и устанавливает `CLOUDCALC_DIR=hw_6`.
2. В **Settings → CI/CD → Runners** проверьте наличие Linux Runner с Docker executor для задач без тегов. Для [rootless BuildKit](https://docs.gitlab.com/ci/docker/using_buildkit/) нужна поддержка вложенных пользовательских пространств имён. Если сборка завершается с `fork/exec /proc/self/exe: operation not permitted`, проверьте [требования BuildKit](https://github.com/moby/buildkit/blob/master/docs/rootless.md#docker). Тесты используют стандартный контейнер `postgres:16-alpine` с временной БД и режимом `trust` в отдельной сети задания.
3. Настройте реестр по инструкции ниже. В **Build → Pipeline editor → Validate** проверьте конфигурацию через [CI Lint](https://docs.gitlab.com/ci/yaml/lint/).
4. Отправьте коммит или выберите **Build → Pipelines → New pipeline** и основную ветку.

### Переменные GitLab для Docker Hub

Создайте в личном пространстве Docker Hub публичный репозиторий `spbu-cloudcalc-2026`. Для публикации нужен [токен Docker Hub](https://docs.docker.com/security/access-tokens/personal-access-tokens/) с правами чтения и записи. Доступ на удаление и Cloud Sandboxes не нужны. Ограничьте срок действия токена.

В **Settings → CI/CD → Variables** добавьте [переменные проекта](https://docs.gitlab.com/ci/variables/#for-a-project). Для обеих выберите тип Variable и отключите Expand variable reference.

| Имя | Значение и настройки |
|---|---|
| `DOCKERHUB_USERNAME` | Docker ID владельца репозитория. Это публичное имя, которое входит в URL образа. |
| `DOCKERHUB_TOKEN` | Токен. Выберите Masked and hidden и Protect variable. Вставляйте его только в поле Value. |

Скрипт передаёт токен через стандартный ввод. Он не выводит токен в журнал. Если задана только одна переменная, публикация завершится ошибкой. Если обе отсутствуют, образы публикуются в GitLab Container Registry через [встроенные переменные](https://docs.gitlab.com/user/packages/container_registry/authenticate_with_container_registry/#use-gitlab-cicd-to-authenticate). Для этого варианта реестр GitLab должен быть включён.

### Как проверить результат в GitLab

Откройте успешный запуск в **Build → Pipelines**. В конце журнала `publish` найдите два digest, ссылку на запуск и ссылку на реестр. Для сдачи приложите обе ссылки и адрес проекта с файлом `.gitlab-ci.yml`. В приватном проекте GitLab для просмотра журнала понадобится доступ.

## Теги в Docker Hub

| Образ | Конкретная сборка | Последняя публикация |
|---|---|---|
| CloudCalc | полный SHA коммита | `latest` |
| PostgreSQL | `db-<SHA>` | `db-latest` |

Для проверки с Docker Hub выполните [запуск опубликованных образов](README.md#запуск-опубликованных-образов). Оба тега с SHA должны указывать на те же образы, что и текущие теги, до следующей публикации.
