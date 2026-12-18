# Облачные и высокопроизводительные вычисления

СПбГУ, 2026. Домашние задания 2–6. Каждая папка содержит полное решение, условия в `TASK.md` и инструкцию по запуску и проверке в `README.md`. Команды выполняются из папки выбранного задания. Соседние папки для работы не нужны.

| Задание | Что проверяем | Баллы |
|---|---|---:|
| [2. Docker Compose](hw_2/) · [Условие](hw_2/TASK.md) | CloudCalc сохраняет историю в PostgreSQL после перезапуска контейнеров | 1 |
| [3. Kubernetes](hw_3/) · [Условие](hw_3/TASK.md) | Nginx передаёт запросы трём репликам FastAPI в Minikube | 2 |
| [4. Микросервисы](hw_4/) · [Условие](hw_4/TASK.md) | Проект видеосервиса по типу Netflix, расчёт нагрузки и доклад на английском | 2 |
| [5. RabbitMQ](hw_5/) · [Условие](hw_5/TASK.md) | Маршрутизация вычислений и обработка ошибок через DLQ | 1 |
| [6. GitLab CI/CD](hw_6/) · [Условие](hw_6/TASK.md) | [GitHub Actions](https://github.com/haphop228/spbu_cloud_hpc_2026/actions/workflows/cloudcalc.yml) проверяет код, запускает тесты и собирает образы приложения и БД. [Конфигурация GitLab CI](.gitlab-ci.yml) сохранена | 1 |

ДЗ 2 и 6 используют одинаковые образы CloudCalc и PostgreSQL. [Успешная сборка и публикация](https://github.com/haphop228/spbu_cloud_hpc_2026/actions/runs/50267375239) · [Теги на Docker Hub](https://hub.docker.com/r/haphop228/spbu-cloudcalc-2026/tags) · [Запуск без сборки](hw_2/README.md#запуск-опубликованных-образов)

Быстрый старт для локального калькулятора с историей вычислений при запущенном Docker с плагином Compose

```sh
cd hw_2
docker compose up --build -d --wait
```

Откройте [CloudCalc](http://127.0.0.1:8000/) или [Swagger UI](http://127.0.0.1:8000/docs). Для остановки выполните `docker compose down`. История останется в томе PostgreSQL.
