# ---------- Этап 1: установка зависимостей ----------
FROM python:3.13.18-alpine3.25 AS builder

# Сначала только список зависимостей: пока он не изменился,
# Docker берёт этот слой из кэша и не скачивает пакеты заново
COPY requirements.txt .
RUN pip install --no-cache-dir --root-user-action=ignore --prefix=/install -r requirements.txt

# ---------- Этап 2: итоговый образ ----------
FROM python:3.13.18-alpine3.25

WORKDIR /app

# Обычный пользователь (не root) и каталог для данных, который ему принадлежит
RUN adduser -D appuser && mkdir /data && chown appuser /data

# Готовые библиотеки из первого этапа
COPY --from=builder /install /usr/local

# Код меняется чаще всего, поэтому копируем его последним
COPY main.py .

USER appuser

EXPOSE 8080

# Python корректно завершается по SIGINT (это то же самое, что Ctrl+C),
# поэтому docker stop не ждёт 10 секунд
STOPSIGNAL SIGINT

CMD ["python", "main.py"]
