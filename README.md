# 🤖 Telegram-бот на Yandex Assistant для вопросов по API Bitrix24

Интеллектуальный чат-бот в Telegram, который отвечает на вопросы разработчиков
по **REST API Bitrix24**. Бот принимает вопрос **текстом или голосом**, ищет ответ
в официальной документации с помощью **Yandex AI Studio (Assistants + RAG)** и
возвращает точный краткий ответ со ссылками на источники.

База знаний — официальная документация Bitrix24: <https://apidocs.bitrix24.ru/>
(используются Markdown-исходники из открытого репозитория
[`bitrix-tools/b24-rest-docs`](https://github.com/bitrix-tools/b24-rest-docs)).

---

## 🧩 Как это работает

```
Пользователь ──текст/голос──▶ Telegram-бот (aiogram)
                                   │
              голос ──▶ Yandex SpeechKit (STT) ──▶ текст
                                   │
                                   ▼
                 Yandex AI Studio Assistant (yandexgpt)
                 + поиск по индексу из документации (RAG)
                                   │
                                   ▼
                       Ответ + источники ──▶ Telegram
                                   │
                                   ▼
                    PostgreSQL (пользователи, threads, лог Q&A)
```

## 🛠 Стек технологий

| Компонент            | Технология                                  |
|----------------------|---------------------------------------------|
| Telegram-бот         | [aiogram 3.x](https://docs.aiogram.dev/)    |
| LLM + RAG            | Yandex AI Studio (`yandex-cloud-ml-sdk`)    |
| Распознавание речи   | Yandex SpeechKit (STT v1)                    |
| База данных          | PostgreSQL                                   |
| ORM                  | SQLAlchemy 2.x (async, `asyncpg`)            |
| Конфигурация         | python-dotenv + pydantic-settings            |

---

## 📁 Структура проекта

```
.
├── main.py                     # точка входа: запуск бота
├── scripts/build_index.py      # one-off: построение RAG-индекса + ассистента
├── app/
│   ├── config.py               # загрузка .env и настройки
│   ├── bot/                    # aiogram: handlers, main, тексты
│   ├── services/               # yandex_assistant.py, speechkit.py
│   ├── db/                     # модели, подключение, репозиторий
│   └── knowledge_base/         # клон документации и сбор .md
├── docker-compose.yml          # PostgreSQL
├── requirements.txt
├── .env.example
└── .gitignore
```

---

## 🔐 Переменные окружения (`.env`)

Все секреты хранятся в `.env` (в репозиторий не коммитится) и загружаются через
`load_dotenv()`. Скопируйте шаблон и заполните:

```bash
cp .env.example .env
```

| Переменная            | Описание                                                                 | Пример                                              |
|-----------------------|--------------------------------------------------------------------------|-----------------------------------------------------|
| `TELEGRAM_BOT_TOKEN`  | Токен бота от [@BotFather](https://t.me/BotFather)                        | `123456789:AAExxxxxxxxxxxxxxxxxxxxxxxxxxx`           |
| `YC_FOLDER_ID`        | ID каталога (folder) в Yandex Cloud                                       | `b1gxxxxxxxxxxxxxxxxx`                               |
| `YC_API_KEY`          | API-ключ сервисного аккаунта (для Assistant и SpeechKit)                  | `AQVNxxxxxxxxxxxxxxxxxxxxxxxxxxxx`                   |
| `YC_ASSISTANT_ID`     | ID ассистента (выдаётся скриптом `build_index`)                          | `fvtxxxxxxxxxxxxxxxxx`                               |
| `YC_SEARCH_INDEX_ID`  | ID поискового индекса (выдаётся скриптом `build_index`)                  | `fvtxxxxxxxxxxxxxxxxx`                               |
| `DATABASE_URL`        | Строка подключения SQLAlchemy (async, `asyncpg`)                         | `postgresql+asyncpg://bitrix_bot:bitrix_bot@localhost:5432/bitrix_bot` |
| `LOG_LEVEL`           | Уровень логирования: `DEBUG`/`INFO`/`WARNING`/`ERROR`                    | `INFO`                                              |
| `MAX_DOCS`            | Максимум `.md`-файлов документации для индексации                       | `300`                                               |

---

## ☁️ Настройка Yandex Cloud

1. Зайдите в [консоль Yandex Cloud](https://console.yandex.cloud/), создайте
   платёжный аккаунт и **каталог (folder)** → скопируйте **`folder_id`**.
2. Убедитесь, что в каталоге доступны сервисы **Yandex AI Studio**
   (Foundation Models / Assistants) и **SpeechKit**.
3. Создайте **сервисный аккаунт** и назначьте ему роли:
   - `ai.assistants.editor`
   - `ai.languageModels.user`
   - `ai.speechkit-stt.user`
4. Создайте **API-ключ** этого сервисного аккаунта → это `YC_API_KEY`.
5. Впишите `YC_FOLDER_ID` и `YC_API_KEY` в `.env`.

---

## 🚀 Запуск

### 1. Зависимости

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. База данных PostgreSQL

**Вариант А — Docker (рекомендуется, кроссплатформенно):**

```bash
docker compose up -d
```

**Вариант Б — Windows без Docker:** установите PostgreSQL через
[установщик с pgAdmin](https://www.postgresql.org/download/windows/), создайте
БД и пользователя `bitrix_bot`, затем поправьте `DATABASE_URL` в `.env`.

**Вариант В — macOS без Docker:** установите [Postgres.app](https://postgresapp.com/)
или `brew install postgresql@16`, создайте базу:
`createdb -U <user> bitrix_bot` и укажите свой `DATABASE_URL` в `.env`.

Таблицы создаются автоматически при первом запуске бота.

### 3. Построение базы знаний (один раз)

```bash
python -m scripts.build_index
```

Скрипт склонирует документацию, загрузит файлы, построит поисковый индекс и
создаст ассистента, после чего напечатает `YC_SEARCH_INDEX_ID` и
`YC_ASSISTANT_ID` — **впишите их в `.env`**.

### 4. Создание Telegram-бота

Откройте [@BotFather](https://t.me/BotFather) → `/newbot` → скопируйте токен в
`TELEGRAM_BOT_TOKEN`.

### 5. Запуск бота

```bash
python main.py
```

Откройте бота в Telegram, отправьте `/start` и задайте вопрос текстом или голосом.

---

## 💬 Примеры вопросов

- «Как создать сделку через `crm.deal.add`?»
- «Какие методы есть для работы с задачами?»
- «Что возвращает `user.get`?»

> ⚠️ Голосовые сообщения распознаются синхронным режимом SpeechKit (до ~30 секунд).

---

## 🗄 Что хранится в БД

- `users` — пользователи Telegram;
- `threads` — связь пользователь → thread в Yandex Assistant (контекст диалога);
- `query_logs` — журнал вопросов и ответов (источник: текст/голос).
