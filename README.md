# Crypto Screener для Bybit

Система автоматического мониторинга криптовалютных инструментов на бирже Bybit с настраиваемыми фильтрами и уведомлениями в Telegram.

## 🚀 Возможности

- ✅ Мониторинг **спот** и **фьючерсных** рынков Bybit
- ✅ Два типа фильтров:
  - **"Изменение цены"** - отслеживание резких движений
  - **"Всплеск объёмов"** - обнаружение аномальной торговой активности
- ✅ Веб-интерфейс для управления фильтрами
- ✅ Real-time уведомления через WebSocket
- ✅ Telegram push-уведомления
- ✅ История и статистика срабатываний
- ✅ Docker-based deployment (один контейнер = вся система)

## 📋 Требования

- **Docker** >= 20.10
- **Docker Compose** >= 2.0
- **Telegram Bot** (токен от @BotFather)

## ⚡ Быстрый старт

### 1. Клонировать репозиторий

```bash
git clone https://github.com/your-username/crypto-screener.git
cd crypto-screener
```

### 2. Создать Telegram бота

1. Открыть [@BotFather](https://t.me/BotFather) в Telegram
2. Отправить `/newbot`
3. Следовать инструкциям
4. Получить **Bot Token** (например: `123456:ABC-DEF1234ghIkl...`)

### 3. Получить Chat ID

1. Отправить `/start` вашему боту
2. Открыть: `https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getUpdates`
3. Найти `"chat":{"id":123456789}`
4. Скопировать **Chat ID**

### 4. Настроить окружение

```bash
# Скопировать шаблон
cp .env.example .env

# Отредактировать .env
nano .env
```

**Заполнить обязательные поля:**
```bash
TELEGRAM_BOT_TOKEN=ваш_токен_здесь
TELEGRAM_CHAT_ID=ваш_chat_id_здесь
```

### 5. Запустить

```bash
# Сборка и запуск
docker-compose up -d --build

# Просмотр логов
docker-compose logs -f backend
```

### 6. Открыть веб-интерфейс

```
http://localhost:3000
```

## 🎯 Использование

### Создание фильтра

1. Открыть http://localhost:3000
2. Нажать **"Создать +"**
3. Выбрать тип фильтра
4. Заполнить параметры
5. Нажать **"Сохранить"**

### Пример фильтра "Изменение цены"

```
Название: Рост 5% на споте
Рынок: Спот
Интервал: 15 минут
Минимальное изменение: 5%
Направление: Рост
Минимальный объём за период: $10,000
Объём 24ч от: $100,000
```

→ Уведомление придёт когда цена вырастет на 5%+ за последние 15 минут

### Пример фильтра "Всплеск объёмов"

```
Название: Всплеск 5x на фьючерсах
Рынок: Фьючерсы
Короткий период: 10 минут
Базовый период: 2 часа
Коэффициент всплеска: 5
Фильтр изменения цены: 2%
Объём 24ч от: $1,000,000
```

→ Уведомление когда объём за 10 минут в 5+ раз больше среднего

## 📊 Структура проекта

```
crypto_screener/
├── backend/              # Python backend (FastAPI)
│   ├── api/             # REST API endpoints
│   ├── screener/        # Движок мониторинга
│   ├── models/          # Pydantic модели
│   └── utils/           # Утилиты
├── frontend/            # Веб-интерфейс
│   ├── js/             # JavaScript
│   └── css/            # Стили
├── data/               # SQLite БД (volume)
├── logs/               # Логи (volume)
└── docker-compose.yml  # Docker оркестрация
```

## 🔧 Конфигурация

### Переменные окружения (.env)

```bash
# Telegram
TELEGRAM_BOT_TOKEN=         # Обязательно!
TELEGRAM_CHAT_ID=           # Обязательно!

# Мониторинг
CHECK_INTERVAL_SECONDS=300  # Частота проверки (5 минут)
COOLDOWN_MINUTES=15         # Cooldown между уведомлениями

# Какие рынки парсить
PARSE_SPOT=true            # Парсить спот
PARSE_FUTURES=true         # Парсить фьючерсы

# База данных
DB_PATH=/data/screener.db

# Логирование
LOG_LEVEL=INFO             # DEBUG для детальных логов
LOG_PATH=/logs/screener.log
```

## 🛠️ Управление

### Полезные команды

```bash
# Запуск
docker-compose up -d

# Остановка
docker-compose down

# Перезапуск
docker-compose restart

# Логи
docker-compose logs -f backend          # Follow логи
docker-compose logs --tail=100 backend  # Последние 100 строк

# Статус
docker-compose ps

# Пересборка (после изменений)
docker-compose up -d --build

# Проверка здоровья
curl http://localhost:8000/health
```

### Бэкап базы данных

```bash
# Создать бэкап
docker cp crypto_screener_backend:/data/screener.db ./backup_$(date +%Y%m%d).db

# Восстановить
docker cp ./backup_20260112.db crypto_screener_backend:/data/screener.db
docker-compose restart backend
```

## 📈 Мониторинг

### API Endpoints

- **Health check:** http://localhost:8000/health
- **API Docs:** http://localhost:8000/docs
- **Frontend:** http://localhost:3000

### Логи

```bash
# Просмотр логов
docker-compose logs -f backend

# Только ошибки
docker-compose logs backend | grep ERROR

# Только срабатывания
docker-compose logs backend | grep "TRIGGERED"
```

### Диагностика

```bash
# Проверить БД
docker exec -it crypto_screener_backend sqlite3 /data/screener.db

# Примеры запросов:
sqlite> SELECT COUNT(*) FROM candles;
sqlite> SELECT COUNT(*) FROM filters WHERE enabled = 1;
sqlite> SELECT * FROM filter_triggers ORDER BY triggered_at DESC LIMIT 5;
sqlite> .quit
```

## ❓ FAQ

### Не приходят уведомления в Telegram?

1. Проверить токен и chat_id в `.env`
2. Проверить что бот не заблокирован
3. Отправить тестовое уведомление:
   ```bash
   curl -X POST http://localhost:8000/api/settings/test-telegram
   ```
4. Проверить логи:
   ```bash
   docker-compose logs backend | grep -i telegram
   ```

### Фильтр не срабатывает?

1. Проверить что фильтр **включён** (toggle в UI)
2. Проверить логи DEBUG:
   ```bash
   # Изменить LOG_LEVEL=DEBUG в .env
   docker-compose restart backend
   docker-compose logs -f backend
   ```
3. Проверить cooldown (15 минут между уведомлениями)
4. Проверить условия фильтра (возможно порог слишком высокий)

### Как узнать сколько монет мониторится?

```bash
curl http://localhost:8000/api/status
```

### Что делать если VPN не работает?

Система автоматически делает 3 попытки с задержкой. Проверить логи:

```bash
docker-compose logs backend | grep -i "network\|retry\|vpn"
```

### Как изменить частоту проверки?

Изменить `CHECK_INTERVAL_SECONDS` в `.env`:

```bash
CHECK_INTERVAL_SECONDS=300  # 5 минут (рекомендуется)
```

Перезапустить:
```bash
docker-compose restart backend
```

## 🔐 Безопасность

### Важно!

- ✅ `.env` **НЕ коммитить в Git** (в `.gitignore`)
- ✅ Использовать `.env.example` как шаблон
- ✅ Не логировать токены
- ✅ Регулярные бэкапы БД

### Если случайно закоммитили .env

```bash
# 1. НЕМЕДЛЕННО сменить токены в @BotFather
# 2. Удалить из истории Git
git filter-branch --force --index-filter \
  "git rm --cached --ignore-unmatch .env" \
  --prune-empty --tag-name-filter cat -- --all

# 3. Force push
git push origin --force --all

# 4. Добавить в .gitignore
echo ".env" >> .gitignore
git add .gitignore
git commit -m "Add .env to gitignore"
```

## 🐛 Troubleshooting

### Контейнер не запускается

```bash
# Проверить логи
docker-compose logs backend

# Проверить что порты свободны
lsof -i :3000
lsof -i :8000

# Пересобрать
docker-compose down
docker-compose up -d --build
```

### БД повреждена

```bash
# Остановить
docker-compose down

# Удалить БД (будет создана заново)
rm data/screener.db

# Запустить
docker-compose up -d
```

### Высокое использование CPU

```bash
# Проверить статистику
docker stats crypto_screener_backend

# Увеличить интервал проверки
# В .env: CHECK_INTERVAL_SECONDS=600 (10 минут)
```

## 📚 Дополнительная документация

- **Техническая спецификация:** [TECHNICAL_SPECIFICATION_V2.md](TECHNICAL_SPECIFICATION_V2.md)
- **План реализации:** [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md)
- **Структура файлов:** [FILE_STRUCTURE.md](FILE_STRUCTURE.md)
- **Требования к коду:** [CODE_REQUIREMENTS.md](CODE_REQUIREMENTS.md)
- **Критические проверки:** [CRITICAL_CHECKS.md](CRITICAL_CHECKS.md)

## 🤝 Поддержка

Если нашли баг или хотите предложить улучшение:

1. Создать Issue на GitHub
2. Или отправить Pull Request

## 📝 Лицензия

MIT License - свободное использование для личных проектов

## ⚠️ Disclaimer

Этот проект создан для образовательных целей и персонального использования. 
Не является финансовым советом. Используйте на свой риск.

---

**Сделано с ❤️ для крипто-трейдеров**

**Версия:** 2.0  
**Дата:** 2026-01-12
