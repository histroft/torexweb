Рендер-сервер:

cd \RENDER-main

$env:RENDER_HOST="127.0.0.1"

$env:RENDER_PORT="5000"

.\.venv\Scripts\python.exe .\api_server.py

Сайт:

cd \RENDER-main\torex_fin\WEB_NST

$env:PORT="5501"

$env:DEBUG="False"

.\.venv\Scripts\python.exe .\run.py
