@echo off
cd /d %~dp0
if not exist .env copy .env.example .env
echo Starting GoldRule Next with MySQL using Docker Compose...
docker compose up --build
pause
