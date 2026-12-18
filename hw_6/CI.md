# GitLab CI/CD для CloudCalc

Пайплайн собирает CloudCalc один раз и отправляет тот же образ в GitLab
Container Registry. Публикация идёт только из основной ветки. Остальные
ветки проходят анализ кода, тесты и сборку.

## Запуск

1. Для запуска нужен проект в GitLab. При импорте всего репозитория
   оставьте корневой `.gitlab-ci.yml`. Он [подключает](https://docs.gitlab.com/ci/yaml/includes/)
   [конфигурацию задания](.gitlab-ci.yml) и задаёт `CLOUDCALC_DIR=hw_6`.
   Если в корне проекта лежит только содержимое этой папки, оставьте её
   `.gitlab-ci.yml`. Тогда `CLOUDCALC_DIR=.`.
2. В **Settings → CI/CD → Runners** проверьте, что доступен Linux Runner
   с Docker executor для задач без тегов. Нужна поддержка
   [rootless BuildKit](https://docs.gitlab.com/ci/docker/using_buildkit/)
   и отдельной сети на каждое задание. Сборка не требует Docker-in-Docker
   или монтирования Docker socket. Runner должен разрешать создание вложенных
   пользовательских пространств имён. Если в начале сборки появляется
   `fork/exec /proc/self/exe: operation not permitted`, проверьте
   [требования BuildKit к среде](https://github.com/moby/buildkit/blob/master/docs/rootless.md#docker).
   Для такого запуска нужен совместимый изолированный Runner.
3. Проверьте, что доступен **Deploy → Container registry**. GitLab сам
   [передаёт учётные данные](https://docs.gitlab.com/user/packages/container_registry/authenticate_with_container_registry/#use-gitlab-cicd-to-authenticate)
   `CI_REGISTRY_USER` и `CI_REGISTRY_PASSWORD` на время задания.
   Вручную задавать пароль не нужно.
4. В **Build → Pipeline editor → Validate** проверьте конфигурацию
   [через CI Lint](https://docs.gitlab.com/ci/yaml/lint/). Для проверки
   правил выберите симуляцию запуска в основной ветке.
5. Отправьте коммит в GitLab или откройте
   [Build → Pipelines → New pipeline](https://docs.gitlab.com/ci/pipelines/#run-a-pipeline-manually)
   и выберите основную ветку проекта.

## Что проверить

| Этап | Результат |
|---|---|
| `lint` | `ruff check app tests` и `ruff format --check app tests` проходят без ошибок. |
| `test` | pytest выполняет тесты с временной PostgreSQL. GitLab получает отчёт JUnit и покрытие в формате Cobertura. |
| `build` | BuildKit собирает образ по Dockerfile и сохраняет OCI-архив `cloudcalc.tar` как артефакт на сутки. |
| `publish` | Skopeo загружает архив под двумя тегами. Один совпадает с полным SHA коммита, второй — `latest`. |

Для [PostgreSQL в CI](https://docs.gitlab.com/ci/services/postgres/) используется
изолированный контейнер `postgres` с базой `cloudcalc_test`. Режим `trust`
разрешает подключения без пароля только в этой временной тестовой среде.
Порт БД на хосте не публикуется.

## Ссылки для сдачи

- Скопируйте URL репозитория с конфигурацией.
- В **Build → Pipelines** откройте успешный запуск основной ветки
  с четырьмя зелёными этапами. Скопируйте URL конкретного запуска.
- В [Deploy → Container registry](https://docs.gitlab.com/user/packages/container_registry/#view-the-tags-of-a-specific-container-image)
  откройте образ и найдите тег с SHA этого коммита. Скопируйте URL
  страницы с тегами. Сразу после публикации SHA и `latest` должны указывать
  на один digest. Следующая публикация изменит `latest`.

Адрес запуска, адрес реестра проекта и путь к образу с тегом SHA также
появятся в логе успешного `publish`. Для закрытого проекта проверяющему
понадобится доступ к исходному коду, пайплайну и реестру.
