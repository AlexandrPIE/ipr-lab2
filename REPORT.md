# Лабораторная работа 2: Docker

**ФИО:** Пимкин Александр Вячеславович

**Группа:** M80-105БВ-26

## 1. Цель работы

Научиться собирать Docker-образ, пробрасывать порты, сохранять данные в volume и подключать их в режиме «только для чтения».

## 2. Структура проекта

```text
app/
├── main.py           # код сервиса (Python, Flask)
├── requirements.txt  # библиотеки с точными версиями
├── Dockerfile        # сборка образа в два этапа
├── .dockerignore     # что не попадает в образ
└── .env.example      # пример настроек
REPORT.md             # отчёт
```

Эндпоинты: `/hit` увеличивает счётчик, `/count` только показывает его.

## 3. Ключевые решения

- **Порядок слоёв.** Сначала библиотеки, в конце код. Код меняется чаще, а библиотеки при этом берутся из кэша.
- **`.dockerignore`.** Исключены `.env` (там могут быть пароли), `.git`, `.venv`, кэш Python и документация: для работы сервиса они не нужны.
- **Запись в volume.** Сервис работает от пользователя `appuser`, поэтому в образе создан каталог `/data`, который ему принадлежит. Пустой volume при первом подключении получает те же права.
- **Ошибка записи.** Сервис ловит `OSError` и возвращает код 500 и JSON с описанием, а не падает.
- **Переменные окружения.** `load_dotenv()` читает файл `.env`, а `os.getenv()` берёт из него `PORT` и `DATA_FILE`. В контейнер они передаются через `--env-file`.

## 4. Инструкция по запуску

Сборка:

```bash
cp app/.env.example app/.env
docker build -t idp-lab2 app
```

Сценарий rw:

```bash
docker volume create lab2-data
docker run -d --name lab2-rw --hostname lab2-rw --env-file app/.env -p 8081:8080 -v lab2-data:/data idp-lab2
curl http://localhost:8081/hit
curl http://localhost:8081/count
docker stop lab2-rw
docker rm lab2-rw
```

Сценарий ro (тот же volume, но с `:ro`):

```bash
docker run -d --name lab2-ro --hostname lab2-ro --env-file app/.env -p 8082:8080 -v lab2-data:/data:ro idp-lab2
curl http://localhost:8082/count
curl -i http://localhost:8082/hit
docker stop lab2-ro
docker rm lab2-ro
```

Сценарий volume:

```bash
docker volume create lab2-volume
docker run -d --name lab2-volume-1 --hostname lab2-volume-1 --env-file app/.env -p 8083:8080 -v lab2-volume:/data idp-lab2
curl http://localhost:8083/hit
docker stop lab2-volume-1
docker rm lab2-volume-1

# новый контейнер с тем же volume
docker run -d --name lab2-volume-2 --hostname lab2-volume-2 --env-file app/.env -p 8083:8080 -v lab2-volume:/data idp-lab2
curl http://localhost:8083/hit
docker volume inspect lab2-volume
docker stop lab2-volume-2
docker rm lab2-volume-2
```

## 5. Лог прогона

### rw

```text
$ docker volume create lab2-data
lab2-data

$ docker run -d --name lab2-rw --hostname lab2-rw --env-file app/.env -p 8081:8080 -v lab2-data:/data idp-lab2
1b654e35b37ef26ee801a33ba51767f1fa0d2f88b2b5ec575b57f74601987315

$ curl -s http://localhost:8081/count
{"container":"lab2-rw","count":0,"file":"/data/counter.txt"}

$ curl -s http://localhost:8081/hit
{"container":"lab2-rw","count":1,"file":"/data/counter.txt"}

$ curl -s http://localhost:8081/hit
{"container":"lab2-rw","count":2,"file":"/data/counter.txt"}

$ curl -s http://localhost:8081/hit
{"container":"lab2-rw","count":3,"file":"/data/counter.txt"}

$ curl -s http://localhost:8081/count
{"container":"lab2-rw","count":3,"file":"/data/counter.txt"}

$ docker exec lab2-rw cat /data/counter.txt; echo
3

$ docker stop lab2-rw
lab2-rw

$ docker rm lab2-rw
lab2-rw
```

Счётчик растёт, значение сохранилось в volume.

### ro

```text
$ docker run -d --name lab2-ro --hostname lab2-ro --env-file app/.env -p 8082:8080 -v lab2-data:/data:ro idp-lab2
e503b34f20db2fc6e14cf8aa60a0a6282fbcf5985bcd6e9c32c33cedb8969337

$ curl -s http://localhost:8082/count
{"container":"lab2-ro","count":3,"file":"/data/counter.txt"}

$ curl -i -s http://localhost:8082/hit
HTTP/1.1 500 INTERNAL SERVER ERROR
Server: Werkzeug/3.1.9 Python/3.13.18
Date: Wed, 23 Dec 2026 17:13:48 GMT
Content-Type: application/json
Content-Length: 253
Connection: close

{"container":"lab2-ro","count":3,"details":"[Errno 30] Read-only file system: '/data/counter.txt'","error":"Запись запрещена: каталог с данными доступен только для чтения","file":"/data/counter.txt"}

$ curl -s http://localhost:8082/count
{"container":"lab2-ro","count":3,"file":"/data/counter.txt"}

$ docker stop lab2-ro
lab2-ro

$ docker rm lab2-ro
lab2-ro
```

Чтение работает, запись запрещена.

### volume

```text
$ docker volume create lab2-volume
lab2-volume

$ docker run -d --name lab2-volume-1 --hostname lab2-volume-1 --env-file app/.env -p 8083:8080 -v lab2-volume:/data idp-lab2
eddc02900604cac3ab7084cd402b5242c5e8003ef64f46f46105dff9e6b7dbd6

$ curl -s http://localhost:8083/hit
{"container":"lab2-volume-1","count":1,"file":"/data/counter.txt"}

$ curl -s http://localhost:8083/hit
{"container":"lab2-volume-1","count":2,"file":"/data/counter.txt"}

$ curl -s http://localhost:8083/hit
{"container":"lab2-volume-1","count":3,"file":"/data/counter.txt"}

$ docker stop lab2-volume-1
lab2-volume-1

$ docker rm lab2-volume-1
lab2-volume-1

$ docker run -d --name lab2-volume-2 --hostname lab2-volume-2 --env-file app/.env -p 8083:8080 -v lab2-volume:/data idp-lab2
19ce8126e64d5c71859f9d4d62ae24339b9e87d71cc2422b4c85b2c200a75928

$ curl -s http://localhost:8083/count
{"container":"lab2-volume-2","count":3,"file":"/data/counter.txt"}

$ curl -s http://localhost:8083/hit
{"container":"lab2-volume-2","count":4,"file":"/data/counter.txt"}

$ docker volume inspect lab2-volume
[
    {
        "CreatedAt": "2026-12-23T20:13:43+03:00",
        "Driver": "local",
        "Labels": null,
        "Mountpoint": "/var/lib/docker/volumes/lab2-volume/_data",
        "Name": "lab2-volume",
        "Options": null,
        "Scope": "local"
    }
]

$ cat ~/OrbStack/docker/volumes/lab2-volume/counter.txt; echo
4

$ docker stop lab2-volume-2
lab2-volume-2

$ docker rm lab2-volume-2
lab2-volume-2
```

После удаления контейнера счётчик продолжился с 3.

Физически volume лежит в `/var/lib/docker/volumes/lab2-volume/_data`. На macOS этот путь находится внутри виртуальной машины Linux, а OrbStack показывает файлы в папке `~/OrbStack/docker/volumes`.

## 6. Ответы на вопросы

**Почему код не может обойти запрет на запись при read-only монтировании?**
Запись запрещает ядро Linux, а не приложение. Перемонтировать каталог обычный контейнер не может: у него нет на это прав, даже если внутри он работает от root.

**Почему без проброса порта сервис недоступен с хоста?**
У контейнера своя изолированная сеть и свой `localhost`. Флаг `-p 8081:8080` связывает порт хоста с портом контейнера, без него на хосте порт никто не слушает.

**Чем удаление контейнера отличается от удаления образа?**
Образ — это шаблон, а контейнер — его запущенный экземпляр. После `docker rm` образ остаётся, и из него можно создать новый контейнер. После `docker rmi` образ нужно собирать или скачивать заново.

## 7. Вывод

Собран Docker-образ с HTTP-сервисом и проверены три сценария. Контейнер можно удалить и создать заново, а важные данные нужно хранить отдельно, в volume.
