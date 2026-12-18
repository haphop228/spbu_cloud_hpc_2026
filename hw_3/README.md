# ДЗ 3. CloudCalc в Kubernetes

[Условия задания](TASK.md) · [Манифесты](k8s/) · [Скрипт запуска](scripts/deploy.sh)

Калькулятор доступен по одному внешнему IP на порту 8080. Nginx отдаёт страницу
и передаёт запросы к API внутреннему Service. Три реплики FastAPI записывают
результаты в общую PostgreSQL. В ответе на вычисление поле `pod` показывает,
какая реплика его выполнила.

## Запуск в Minikube

Все команды выполняйте из этой папки. Нужны запущенный Docker, Minikube,
kubectl, Bash и OpenSSL. Для проверки через HTTP нужен Python 3.10+.

```bash
./scripts/deploy.sh
minikube -p cloudcalc-hw3 tunnel --bind-address=127.0.0.1
```

На macOS при отдельных установках Docker CLI и Compose для сборки может также понадобиться плагин Buildx.

Скрипт запускает отдельный одноузловой профиль `cloudcalc-hw3` с драйвером
Docker и [сохраняет текущий контекст kubectl](https://minikube.sigs.k8s.io/docs/commands/start/).
Он собирает оба образа локально через Docker, загружает их в Minikube,
создаёт namespace `cloudcalc`
и ждёт готовности PostgreSQL, backend и frontend. Повторный запуск обновляет
приложение с сохранением истории.

Оставьте [туннель Minikube](https://minikube.sigs.k8s.io/docs/handbook/accessing/#loadbalancer-access)
открытым. Система может запросить права для добавления маршрута. Во втором
терминале дождитесь IP вместо `<pending>` в строке `frontend`.

```bash
kubectl --context cloudcalc-hw3 -n cloudcalc get deployments,services,pvc
IP=$(kubectl --context cloudcalc-hw3 -n cloudcalc get service frontend -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
URL="http://$IP:8080"
echo "$URL"
```

Откройте выведенный адрес в браузере. Swagger UI доступен по пути `/docs`.
Этот IP нужен для доступа с компьютера за пределами кластера. В Minikube
он может быть локальным, например `127.0.0.1`.

Если туннель недоступен, для проверки приложения запустите в отдельном терминале
`kubectl --context cloudcalc-hw3 -n cloudcalc port-forward svc/frontend 18080:8080`
и задайте `URL=http://127.0.0.1:18080` в терминале с тестами. Такой запуск
проверяет Nginx и API. Выдачу внешнего IP проверяйте через туннель.

## Проверка результата

В выводе `get deployments,services,pvc` у backend должно быть `3/3` готовых
реплик, у frontend и postgres — по `1/1`. Статус тома — `Bound`.

```bash
curl -fsS "$URL/api/calculations" -H 'Content-Type: application/json' \
  -d '{"a":"2","b":"3","op":"add"}'
curl -fsS "$URL/api/calculations"
python3 scripts/check.py "$URL"
```

Первый запрос должен вернуть результат 5, второй — историю с этим вычислением.
Скрипт проверяет страницу, `/healthz`, `/readyz`, результат и его наличие
в истории. Он добавляет до 24 вычислений и показывает имена ответивших Pod.
Ожидаются как минимум две разные реплики. Порядок ответов может меняться.

### Восстановление реплики

Удалите один Pod backend только в учебном кластере и повторите тест.

```bash
POD=$(kubectl --context cloudcalc-hw3 -n cloudcalc get pods -l app=backend -o jsonpath='{.items[0].metadata.name}')
kubectl --context cloudcalc-hw3 -n cloudcalc delete pod "$POD"
kubectl --context cloudcalc-hw3 -n cloudcalc rollout status deployment/backend --timeout=120s
kubectl --context cloudcalc-hw3 -n cloudcalc get pods -l app=backend
python3 scripts/check.py "$URL"
```

После восстановления снова должно быть три готовых Pod. Один из них получит
новое имя. История предыдущих вычислений останется в PostgreSQL.

### Тесты Python без кластера

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pytest -q
```

## Устройство приложения

```mermaid
flowchart LR
    Client[Браузер] -->|8080| LB[frontend LoadBalancer]
    LB --> Web[Nginx]
    Web -->|8080 → 8000| API[backend ClusterIP]
    API --> A[FastAPI 1]
    API --> B[FastAPI 2]
    API --> C[FastAPI 3]
    A & B & C --> DB[(PostgreSQL)]
    DB --> PVC[postgres-data]
```

| Компонент | Манифесты | Назначение |
|---|---|---|
| Frontend | [Deployment](k8s/frontend-deployment.yaml), [Service](k8s/frontend-service.yaml) | [Nginx](frontend/default.conf) обслуживает статику и проксирует запросы к FastAPI. |
| Backend | [Deployment](k8s/backend-deployment.yaml), [Service](k8s/backend-service.yaml) | Внутренний адрес `backend:8000`. Liveness проверяет процесс, readiness проверяет доступность БД. |
| PostgreSQL | [Deployment, Service и PVC](k8s/postgres.yaml) | Один экземпляр на `postgres:5432`. Том на 1 GiB сохраняет данные при пересоздании Pod. |
| Настройки | [ConfigMap](k8s/configmap.yaml), [скрипт запуска](scripts/deploy.sh) | Имя БД, пользователь и хост в ConfigMap. При первом запуске скрипт генерирует пароль и передаёт его в Secret `db-credentials`. |

Реплики защищают от сбоя отдельного Pod backend. При отказе единственного
узла Minikube или PostgreSQL приложение останется недоступным до восстановления.

## Остановка и удаление

Закройте туннель сочетанием Ctrl+C. Для обычной паузы достаточно
`minikube -p cloudcalc-hw3 stop`. Чтобы удалить Deployment и Service
из работающего кластера, сохранив том с историей, ConfigMap и Secret, выполните
`./scripts/remove.sh`. Вернуть приложение можно через `./scripts/deploy.sh`.

Команда `minikube -p cloudcalc-hw3 delete` удаляет весь учебный кластер
вместе с базой данных. Используйте её только для полного сброса.
