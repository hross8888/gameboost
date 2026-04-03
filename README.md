# Развертывание проекта gameboost

## Шаг 1. Установка системных зависимостей

Устанавливаем необходимые системные пакеты:

```bash
sudo apt-get install nginx redis-server supervisor python3.10-venv python3.10-dev
```

## Шаг 2. Настройка Nginx

Настраиваем Nginx. Можно использовать файл `/etc/nginx/sites-enabled/default` или создать отдельный файл домена.

Пример конфига default. Замени домен на свой:

```nginx
server {
  listen 80;
  listen [::]:80;
  server_name gameboost.i3a4em.ru www.gameboost.i3a4em.ru;

  root /var/www/html;

  location /gameboost/ {
    proxy_pass http://127.0.0.1:6957;
    proxy_http_version 1.1;
    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection "upgrade";
    proxy_set_header Host $host;
    proxy_set_header REMOTE_ADDR $http_cf_connecting_ip;
    proxy_set_header X-Scheme $scheme;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Real-IP $remote_addr;
  }
}
```

Если был создан отдельный файл домена в `/etc/nginx/sites-available`, создаем симлинк в `/etc/nginx/sites-enabled`:

```bash
sudo find /etc/nginx/sites-available -type f -exec ln -sf {} /etc/nginx/sites-enabled/ \;
```

## Шаг 3. Настройка Supervisor

Создаем файл `/etc/supervisor/conf.d/app.conf` со следующим содержимым:

```ini
[program:main]
directory=/root/gameboost
command=/bin/bash -c 'kill -9 $(lsof -t -i:6957) 2>/dev/null || true; /root/gameboost/venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 6957 --reload --log-level info --access-log'
user=root
autostart=true
autorestart=true
stdout_logfile=/root/gameboost/log/supervisor.log
stderr_logfile=/root/gameboost/log/supervisor_err.log
stdout_logfile_maxbytes=10MB
stderr_logfile_maxbytes=10MB
stdout_logfile_backups=5
stderr_logfile_backups=5
rlimit_nofile=65535
```

Создаем папку для логов
```bash
mkdir -p /root/gameboost/log
```

## Шаг 4. Создание виртуального окружения

Создаем виртуальное окружение Python:

```bash
python3 -m venv /root/gameboost/venv
```

## Шаг 5. Установка зависимостей Python

Переходим в директорию проекта, активируем виртуальное окружение и устанавливаем зависимости:

```bash
cd /root/gameboost
source venv/bin/activate
pip install -r requirements.txt
```

## Шаг 6. Инициализация Aerich

Инициализируем Aerich для работы с миграциями:

```bash
aerich init -t app.db.tortoise_orm.TORTOISE_ORM
aerich init-db
```


## Шаг 8. Запуск

```bash
sudo systemctl restart nginx
sudo service supervisor restart
```