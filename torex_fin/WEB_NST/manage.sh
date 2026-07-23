#!/bin/bash

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

PROJECT_DIR="/home/alex/production/WEB_NST"
cd "$PROJECT_DIR"

get_port() {
    PORT=$(grep -E "^[[:space:]]*PORT\s*=\s*[0-9]+" config.py | grep -oE '[0-9]+' | head -1)
    if [ -z "$PORT" ]; then
        PORT=5300
    fi
    echo "$PORT"
}

get_ip() {
    IP=$(hostname -I | awk '{print $1}')
    if [ -z "$IP" ]; then
        IP="localhost"
    fi
    echo "$IP"
}

status() {
    if pgrep -f "gunicorn.*wsgi:app" > /dev/null; then
        PID=$(pgrep -f "gunicorn.*wsgi:app" | head -1)
        PORT=$(get_port)
        IP=$(get_ip)
        WORKERS=$(pgrep -f "gunicorn.*wsgi:app" | wc -l)
        echo -e "${GREEN}✅ Сервер запущен (Gunicorn)${NC}"
        echo -e "${GREEN}   Главный PID: $PID${NC}"
        echo -e "${GREEN}   Воркеров: $WORKERS${NC}"
        echo -e "${GREEN}🌐 Локальный адрес: http://localhost:${PORT}${NC}"
        echo -e "${GREEN}🌐 Сетевой адрес: http://${IP}:${PORT}${NC}"
        return 0
    else
        echo -e "${RED}❌ Сервер не запущен${NC}"
        return 1
    fi
}

start() {
    if status > /dev/null 2>&1; then
        echo -e "${YELLOW}⚠️ Сервер уже запущен${NC}"
        return 0
    fi
    
    echo -e "${GREEN}🚀 Запуск Gunicorn сервера...${NC}"
    
    mkdir -p logs orders backup temp
    
    cd "$PROJECT_DIR"
    source .venv/bin/activate
    
    PORT=$(get_port)
    
    # НЕ очищаем лог, а добавляем разделитель
    echo "========== $(date) - ЗАПУСК СЕРВЕРА ==========" >> logs/gunicorn.log
    
    # Запуск Gunicorn с отключенной буферизацией
    nohup python -u -m gunicorn --workers 8 \
                   --bind 0.0.0.0:$PORT \
                   --timeout 120 \
                   --access-logfile logs/access.log \
                   --error-logfile logs/error.log \
                   --log-level info \
                   wsgi:app >> logs/gunicorn.log 2>&1 &
    
    echo $! > gunicorn.pid
    
    sleep 2
    
    if status > /dev/null 2>&1; then
        IP=$(get_ip)
        echo -e "${GREEN}✅ Сервер успешно запущен${NC}"
        echo -e "${GREEN}🌐 Локальный адрес: http://localhost:${PORT}${NC}"
        echo -e "${GREEN}🌐 Сетевой адрес: http://${IP}:${PORT}${NC}"
        echo -e "${YELLOW}📝 Логи: ./manage.sh logs${NC}"
    else
        echo -e "${RED}❌ Ошибка запуска. Проверьте logs/gunicorn.log${NC}"
        return 1
    fi
}

stop() {
    if ! status > /dev/null 2>&1; then
        echo -e "${YELLOW}⚠️ Сервер не запущен${NC}"
        return 0
    fi
    
    echo -e "${YELLOW}🛑 Остановка сервера...${NC}"
    
    # Добавляем запись в лог перед остановкой
    echo "========== $(date) - ОСТАНОВКА СЕРВЕРА ==========" >> logs/gunicorn.log
    
    pkill -f "gunicorn.*wsgi:app"
    sleep 2
    
    if pgrep -f "gunicorn.*wsgi:app" > /dev/null; then
        echo -e "${YELLOW}Принудительная остановка...${NC}"
        pkill -9 -f "gunicorn.*wsgi:app"
        sleep 1
    fi
    
    rm -f gunicorn.pid
    echo -e "${GREEN}✅ Сервер остановлен${NC}"
}

restart() {
    echo -e "${YELLOW}🔄 Перезапуск сервера...${NC}"
    stop
    sleep 2
    start
}

logs() {
    if [ -f "logs/gunicorn.log" ]; then
        echo -e "${BLUE}📋 Логи Gunicorn (Ctrl+C для выхода)${NC}"
        echo -e "${YELLOW}================================${NC}"
        tail -f logs/gunicorn.log
    else
        echo -e "${RED}❌ Файл логов не найден: logs/gunicorn.log${NC}"
    fi
}

access() {
    if [ -f "logs/access.log" ]; then
        echo -e "${BLUE}📋 Access логи (Ctrl+C для выхода)${NC}"
        echo -e "${YELLOW}================================${NC}"
        tail -f logs/access.log
    else
        echo -e "${RED}❌ Файл access логов не найден${NC}"
    fi
}

error() {
    if [ -f "logs/error.log" ]; then
        echo -e "${BLUE}📋 Error логи (Ctrl+C для выхода)${NC}"
        echo -e "${YELLOW}================================${NC}"
        tail -f logs/error.log
    else
        echo -e "${RED}❌ Файл error логов не найден${NC}"
    fi
}

workers() {
    if status > /dev/null 2>&1; then
        echo -e "${BLUE}📊 Информация о воркерах:${NC}"
        pgrep -f "gunicorn.*wsgi:app" | while read pid; do
            echo -e "   PID: $pid"
        done
    fi
}

case "$1" in
    start)
        start
        ;;
    stop)
        stop
        ;;
    restart)
        restart
        ;;
    status)
        status
        ;;
    logs)
        logs
        ;;
    access)
        access
        ;;
    error)
        error
        ;;
    workers)
        workers
        ;;
    *)
        echo "Использование: $0 {start|stop|restart|status|logs|access|error|workers}"
        echo ""
        echo "Команды:"
        echo "  start   - запустить сервер"
        echo "  stop    - остановить сервер"
        echo "  restart - перезапустить сервер"
        echo "  status  - проверить статус"
        echo "  logs    - просмотреть основной лог"
        echo "  access  - просмотреть access лог"
        echo "  error   - просмотреть error лог"
        echo "  workers - показать информацию о воркерах"
        exit 1
        ;;
esac
