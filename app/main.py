import errno
import os
import threading

from dotenv import load_dotenv
from flask import Flask

load_dotenv()

PORT = int(os.getenv("PORT", "8080"))
DATA_FILE = os.getenv("DATA_FILE", "/data/counter.txt")

CONTAINER_NAME = os.uname().nodename

app = Flask(__name__)
app.json.ensure_ascii = False

lock = threading.Lock()


def read_count():
    """Прочитать счётчик из файла. Если файла ещё нет, вернуть 0."""
    if not os.path.exists(DATA_FILE):
        return 0
    with open(DATA_FILE) as file:
        return int(file.read().strip() or 0)


def write_count(count):
    """Записать новое значение счётчика в файл."""
    with open(DATA_FILE, "w") as file:
        file.write(str(count))


def make_answer(count):
    """Собрать ответ, который сервис отдаёт в виде JSON."""
    return {
        "count": count,
        "container": CONTAINER_NAME,
        "file": DATA_FILE,
    }


@app.get("/hit")
def add_hit():
    """Увеличить счётчик на 1 и вернуть новое значение."""
    with lock:
        count = read_count()
        try:
            write_count(count + 1)
        except OSError as error:
            if error.errno == errno.EROFS:
                message = "Запись запрещена: каталог с данными доступен только для чтения"
            else:
                message = "Не удалось записать счётчик в файл"
            answer = make_answer(count)
            answer["error"] = message
            answer["details"] = str(error)
            return answer, 500

    return make_answer(count + 1)


@app.get("/count")
def show_count():
    """Вернуть текущее значение счётчика, ничего не записывая."""
    with lock:
        return make_answer(read_count())


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=PORT)
