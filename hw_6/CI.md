# GitLab CI/CD для CloudCalc

[Конфигурация](.gitlab-ci.yml) выполняет четыре этапа. Публикация запускается только в основной ветке после успешных проверок. В проекте с Docker Hub защитите основную ветку и настройте обе переменные до запуска.

| Этап | Результат |
|---|---|
| `lint` | Ruff проверяет код и форматирование в `app` и `tests`. |
| `test` | pytest использует временную PostgreSQL. GitLab получает отчёт JUnit и покрытие Cobertura. |
| `build` | BuildKit собирает [приложение](Dockerfile) и [базу](db/Dockerfile) в два OCI-архива. GitLab передаёт их следующему заданию. |
| `publish` | [Скрипт](publish.sh) отправляет образы через Skopeo и проверяет, что для каждого образа теги с SHA и текущей версией имеют одинаковый digest. |

## Запуск

1. Поместите содержимое этой папки в корень проекта GitLab, включая скрытые `.gitlab-ci.yml` и `.dockerignore`. Тогда `CLOUDCALC_DIR=.`. Для запуска из общего репозитория корневой файл [подключает конфигурацию](https://docs.gitlab.com/ci/yaml/includes/) и устанавливает `CLOUDCALC_DIR=hw_6`.
2. В **Settings → CI/CD → Runners** проверьте наличие Linux Runner с Docker executor для задач без тегов. Для [rootless BuildKit](https://docs.gitlab.com/ci/docker/using_buildkit/) нужна поддержка вложенных пользовательских пространств имён. Если сборка завершается с `fork/exec /proc/self/exe: operation not permitted`, проверьте [требования BuildKit](https://github.com/moby/buildkit/blob/master/docs/rootless.md#docker). Тесты используют стандартный контейнер `postgres:16-alpine` с временной БД и режимом `trust` в отдельной сети задания.
3. Настройте реестр по инструкции ниже. В **Build → Pipeline editor → Validate** проверьте конфигурацию через [CI Lint](https://docs.gitlab.com/ci/yaml/lint/).
4. Отправьте коммит или выберите **Build → Pipelines → New pipeline** и основную ветку.

## Docker Hub

Создайте в личном пространстве Docker Hub публичный репозиторий `spbu-cloudcalc-2026`. Для публикации нужен [токен Docker Hub](https://docs.docker.com/security/access-tokens/personal-access-tokens/) с правами чтения и записи. Доступ на удаление и Cloud Sandboxes не нужны. Ограничьте срок действия токена.

В **Settings → CI/CD → Variables** добавьте [переменные проекта](https://docs.gitlab.com/ci/variables/#for-a-project). Для обеих выберите тип Variable и отключите Expand variable reference.

| Имя | Значение и настройки |
|---|---|
| `DOCKERHUB_USERNAME` | Docker ID владельца репозитория. Это публичное имя, которое входит в URL образа. |
| `DOCKERHUB_TOKEN` | Токен. Выберите Masked and hidden и Protect variable. Вставляйте его только в поле Value. |

Скрипт передаёт токен через стандартный ввод. Он не выводит токен в журнал. Если задана только одна переменная, публикация завершится ошибкой. Если обе отсутствуют, образы публикуются в GitLab Container Registry через [встроенные переменные](https://docs.gitlab.com/user/packages/container_registry/authenticate_with_container_registry/#use-gitlab-cicd-to-authenticate). Для этого варианта реестр GitLab должен быть включён.

## Как проверить результат и получить ссылки

Откройте успешный запуск в **Build → Pipelines**. В конце журнала `publish` найдите два digest, ссылку на запуск и ссылку на реестр. Для сдачи приложите обе ссылки и адрес проекта с файлом `.gitlab-ci.yml`. В приватном проекте GitLab для просмотра журнала понадобится доступ.

| Образ | Конкретная сборка | Последняя публикация |
|---|---|---|
| CloudCalc | полный SHA коммита GitLab | `latest` |
| PostgreSQL | `db-<SHA>` | `db-latest` |

Для проверки с Docker Hub выполните [запуск опубликованных образов](README.md#запуск-опубликованных-образов). Оба тега с SHA должны указывать на те же образы, что и текущие теги, до следующей публикации.
