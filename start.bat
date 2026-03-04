@echo off
echo.
echo  Starting ILAS Development Environment...
echo.

if not exist backend\.env (
    echo  Creating backend\.env from template...
    copy backend\.env.example backend\.env
    echo  Created backend\.env - You may want to add your GROQ_API_KEY
)

echo.
echo  Starting Docker containers...
docker-compose up -d

echo.
echo  Waiting for database to be ready...
timeout /t 5 /nobreak > nul

echo.
echo  ILAS is starting!
echo.
echo  Services:
echo    Backend API:  http://localhost:8000
echo    Frontend:     http://localhost:5173
echo    API Docs:     http://localhost:8000/docs
echo.
echo  Useful commands:
echo    View logs:    docker-compose logs -f
echo    Stop:         docker-compose down
echo    Reset DB:     docker-compose down -v ^&^& docker-compose up -d
echo.
pause
