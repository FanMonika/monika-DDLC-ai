@echo off
setlocal
cd /d "%~dp0"
title Monika — Setup
chcp 65001 >nul 2>&1

set "LOG=%~dp0install_log.txt"
echo ============================================= > "%LOG%"
echo Monika install log — %DATE% %TIME%          >> "%LOG%"
echo ============================================= >> "%LOG%"

:: ══════════════════════════════════════════════════════════════════
::   Цвета (работают в Windows 10/11)
:: ══════════════════════════════════════════════════════════════════
for /f %%a in ('echo prompt $E ^| cmd') do set "ESC=%%a"
set "PINK=%ESC%[95m"
set "GREEN=%ESC%[92m"
set "RED=%ESC%[91m"
set "YELLOW=%ESC%[93m"
set "CYAN=%ESC%[96m"
set "RESET=%ESC%[0m"
set "BOLD=%ESC%[1m"

cls
echo.
echo %PINK%%BOLD%  ╔══════════════════════════════════════════════════════════╗%RESET%
echo %PINK%%BOLD%  ║                                                          ║%RESET%
echo %PINK%%BOLD%  ║          M O N I K A  —  A I  A S S I S T A N T        ║%RESET%
echo %PINK%%BOLD%  ║                      Setup V10                           ║%RESET%
echo %PINK%%BOLD%  ║                                                          ║%RESET%
echo %PINK%%BOLD%  ╚══════════════════════════════════════════════════════════╝%RESET%
echo.
echo  %CYAN%Автоматическая установка: Python + библиотеки + сборка EXE%RESET%
echo  %CYAN%Занимает около 3-7 минут. Просто подожди.%RESET%
echo.

:: ══════════════════════════════════════════════════════════════════
::   0. Проверка файлов проекта
:: ══════════════════════════════════════════════════════════════════
echo  %YELLOW%[0/4]%RESET% Проверка файлов проекта...

if not exist "%~dp0monika.py" (
    echo.
    echo  %RED%[X] Файл monika.py не найден рядом с install.bat%RESET%
    echo      Убедись что ты распаковал ВЕСЬ архив целиком,
    echo      а не только install.bat.
    echo.
    pause & exit /b 1
)
if not exist "%~dp0requirements.txt" (
    echo.
    echo  %RED%[X] Файл requirements.txt не найден рядом с install.bat%RESET%
    echo      Убедись что ты распаковал ВЕСЬ архив целиком.
    echo.
    pause & exit /b 1
)
echo  %GREEN%[OK]%RESET% Файлы проекта найдены.
echo.

:: ══════════════════════════════════════════════════════════════════
::   1. Поиск / установка Python
:: ══════════════════════════════════════════════════════════════════
echo  %YELLOW%[1/4]%RESET% Поиск Python...


:: Проверяем, что Python реально запускается (where находит и пустышку из Microsoft Store)
set "PY="
py -3 --version >nul 2>&1 && set "PY=py -3"
if not defined PY python --version >nul 2>&1 && set "PY=python"

if not defined PY (
    echo.
    echo  %YELLOW%[!]%RESET% Python не найден. Пробую установить автоматически...
    echo      ^(потребуется интернет и пару минут^)
    echo.
    winget install -e --id Python.Python.3.12 --silent --accept-package-agreements --accept-source-agreements >> "%LOG%" 2>&1
)

:: обновляем PATH без перезапуска (системный и пользовательский)
if not defined PY for /f "delims=" %%i in ('powershell -NoProfile -Command "[Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User')"') do set "PATH=%%i;%PATH%"
if not defined PY py -3 --version >nul 2>&1 && set "PY=py -3"
if not defined PY python --version >nul 2>&1 && set "PY=python"

if not defined PY (
    echo.
    echo  %RED%[X] Не удалось установить Python автоматически.%RESET%
    echo.
    echo  Установи вручную ^(2 минуты^):
    echo    1. Открой https://www.python.org/downloads/
    echo    2. Скачай и запусти установщик
    echo    3. Обязательно отметь: %BOLD%"Add Python to PATH"%RESET%
    echo    4. Снова запусти install.bat
    echo.
    pause & exit /b 1
)

:: Показываем версию Python
for /f "tokens=*" %%v in ('%PY% --version 2^>^&1') do set PYVER=%%v
echo  %GREEN%[OK]%RESET% %PYVER% найден.
echo.

:: ══════════════════════════════════════════════════════════════════
::   2. Установка библиотек
:: ══════════════════════════════════════════════════════════════════
echo  %YELLOW%[2/4]%RESET% Установка библиотек...
echo       Это займёт 3-5 минут. Не закрывай окно!
echo.

:: Обновляем pip
%PY% -m pip install --upgrade pip --quiet >> "%LOG%" 2>&1

:: Убираем старый pygame (конфликтует с pygame-ce)
%PY% -m pip show pygame >nul 2>&1 && %PY% -m pip uninstall pygame pygame-ce -y >> "%LOG%" 2>&1

:: Устанавливаем основные зависимости из requirements.txt
echo       Шаг 1/3: основные библиотеки...
%PY% -m pip install -r requirements.txt --prefer-binary --quiet >> "%LOG%" 2>&1
if errorlevel 1 (
    echo.
    echo  %RED%[X] Ошибка установки основных библиотек.%RESET%
    echo      Проверь интернет и запусти install.bat снова.
    echo      Подробности: install_log.txt
    echo.
    pause & exit /b 1
)

:: Нужные программе библиотеки (на случай, если их нет в requirements.txt)
%PY% -m pip install pygame-ce pypdf --prefer-binary --quiet >> "%LOG%" 2>&1
if errorlevel 1 (
    echo  %RED%[X] Не установились pygame-ce / pypdf. Подробности: install_log.txt%RESET%
    pause & exit /b 1
)

:: Устанавливаем edge-tts (TTS от Microsoft, бесплатный)
echo       Шаг 2/3: edge-tts ^(голос Моники^)...
%PY% -m pip install edge-tts --quiet >> "%LOG%" 2>&1
if errorlevel 1 (
    echo  %YELLOW%[!]%RESET% edge-tts не установился. Голос будет отключён.
    echo      ^(всё остальное работает нормально^)
    echo      Попробуй вручную: pip install edge-tts
) else (
    echo  %GREEN%[OK]%RESET% edge-tts установлен.
)

:: Устанавливаем pyvts (управление VTube Studio из Python)
echo       Шаг 3/3: pyvts ^(lip sync с VTube Studio^)...
%PY% -m pip install pyvts --quiet >> "%LOG%" 2>&1
if errorlevel 1 (
    echo  %YELLOW%[!]%RESET% pyvts не установился. Lip sync через VTube Studio будет отключён.
    echo      Попробуй вручную: pip install pyvts
) else (
    echo  %GREEN%[OK]%RESET% pyvts установлен.
)

:: Устанавливаем Nuitka (основной способ сборки — компилирует в C,
:: код практически невозможно восстановить декомпилятором) и
:: PyInstaller как запасной вариант, если Nuitka не соберётся
:: (например, нет интернета для скачивания компилятора).
%PY% -m pip install nuitka ordered-set zstandard --quiet >> "%LOG%" 2>&1
%PY% -m pip install pyinstaller --quiet >> "%LOG%" 2>&1
if errorlevel 1 (
    echo  %RED%[X] Не установился PyInstaller. Подробности: install_log.txt%RESET%
    pause & exit /b 1
)

echo.
echo  %GREEN%[OK]%RESET% Все библиотеки установлены.
echo.

:: ══════════════════════════════════════════════════════════════════
::   3. Сборка Monika.exe
:: ══════════════════════════════════════════════════════════════════
echo  %YELLOW%[3/4]%RESET% Сборка Monika.exe...
echo       Пробую Nuitka ^(надёжнее прячет исходный код^). Если не получится —
echo       соберу через PyInstaller. Обычно 2-6 минут. Не закрывай окно.
echo.

set "BUILD_OK=0"
set "BUILD_METHOD="

echo  Если Моника запущена, закрой её через трей перед обновлением.




:: ---- Попытка 1: Nuitka (компиляция в нативный код) ----
%PY% -m nuitka --onefile --windows-console-mode=disable --mingw64 ^
    --assume-yes-for-downloads --enable-plugin=tk-inter ^
    --include-package=edge_tts --include-package=pyvts ^
    --include-package=pystray --include-package=cv2 ^
    --include-data-files=certs/gigachat.pem=certs/gigachat.pem ^
    --output-filename=Monika.exe --output-dir=nuitka_dist ^
    --remove-output monika.py >> "%LOG%" 2>&1

if exist "nuitka_dist\Monika.exe" (
    copy /y "nuitka_dist\Monika.exe" "Monika.exe" >> "%LOG%" 2>&1
    if not errorlevel 1 if exist "Monika.exe" (
        set "BUILD_OK=1"
        set "BUILD_METHOD=Nuitka"
    )
    rmdir /s /q nuitka_dist >nul 2>&1
) else (
    echo  %YELLOW%[!]%RESET% Nuitka не собралась ^(нет компилятора/интернета?^). Пробую PyInstaller...
    rmdir /s /q nuitka_dist >nul 2>&1
)

:: ---- Попытка 2: PyInstaller (запасной вариант) ----
if not "%BUILD_OK%"=="1" (
    %PY% -m PyInstaller --noconfirm --onefile --windowed --noupx ^
        --name Monika ^
        --add-data "certs/gigachat.pem;certs" ^
        --hidden-import pystray._win32 ^
        --hidden-import edge_tts ^
        --hidden-import edge_tts.communicate ^
        --hidden-import pyvts ^
        --hidden-import asyncio ^
        --hidden-import aiohttp ^
        --hidden-import aiofiles ^
        --collect-submodules pystray ^
        --collect-submodules edge_tts ^
        --collect-all cv2 ^
        monika.py >> "%LOG%" 2>&1

    if exist "dist\Monika.exe" (
        set "BUILD_OK=1"
        set "BUILD_METHOD=PyInstaller"
    )
)

if not "%BUILD_OK%"=="1" (
    echo.
    echo  %RED%[X] Сборка не удалась ни через Nuitka, ни через PyInstaller.%RESET%
    echo      Подробности в конце файла install_log.txt
    echo      ^(ищи строки с ERROR или Traceback^)
    echo.
    echo      Проверь путь к проекту и ошибки в install_log.txt.



    echo.
    pause & exit /b 1
)

echo  %GREEN%[OK]%RESET% Собрано через %BUILD_METHOD%.

if "%BUILD_METHOD%"=="PyInstaller" (
    copy /y "dist\Monika.exe" "Monika.exe" >> "%LOG%" 2>&1
    if errorlevel 1 (
        echo.
        echo  %RED%[X] Не удалось скопировать Monika.exe в папку проекта.%RESET%
        echo      Закрой Monika ^(иконка в трее или Диспетчер задач^),
        echo      проверь что папка не защищена от записи, и повтори.
        echo      Подробности: install_log.txt
        echo.
        pause & exit /b 1
    )
    rmdir /s /q dist  >nul 2>&1
    rmdir /s /q build >nul 2>&1
    del /q Monika.spec >nul 2>&1
)

if not exist "Monika.exe" (
    echo.
    echo  %RED%[X] Не найден файл Monika.exe.%RESET%
    echo      Проверь журнал установки и уведомления защиты Windows.
    echo.
    pause & exit /b 1
)

echo  %GREEN%[OK]%RESET% Monika.exe готов.
echo.

:: ══════════════════════════════════════════════════════════════════
::   4. Ярлык на рабочем столе
:: ══════════════════════════════════════════════════════════════════
echo  %YELLOW%[4/4]%RESET% Создание ярлыка на рабочем столе...

:: Через PowerShell: VBS-файл в UTF-8 ломал пути с кириллицей
set "MK_DIR=%CD%"
powershell -NoProfile -Command "$ErrorActionPreference='Stop'; $d=[Environment]::GetFolderPath('Desktop'); $s=(New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $d 'Monika.lnk')); $s.TargetPath=Join-Path $env:MK_DIR 'Monika.exe'; $s.WorkingDirectory=$env:MK_DIR; $s.Description='Monika AI Assistant'; $s.Save()" >> "%LOG%" 2>&1
if errorlevel 1 (
    echo  %YELLOW%[!]%RESET% Ярлык создать не удалось, запускай Monika.exe из папки.
) else (
    echo  %GREEN%[OK]%RESET% Ярлык создан на рабочем столе.
)
echo.

:: ══════════════════════════════════════════════════════════════════
::   5. Готово!
:: ══════════════════════════════════════════════════════════════════
echo.
echo %GREEN%%BOLD%  ╔══════════════════════════════════════════════════════════╗%RESET%
echo %GREEN%%BOLD%  ║                                                          ║%RESET%
echo %GREEN%%BOLD%  ║               УСТАНОВКА ЗАВЕРШЕНА!  ✓                   ║%RESET%
echo %GREEN%%BOLD%  ║                                                          ║%RESET%
echo %GREEN%%BOLD%  ╚══════════════════════════════════════════════════════════╝%RESET%
echo.
echo  Дальше запускай только %BOLD%Monika.exe%RESET% ^(или ярлык на рабочем столе^).
echo  install.bat больше не нужен.
echo.
echo  %PINK%%BOLD%  ВАЖНО — первый запуск:%RESET%
echo.
echo   1. Вставь API ключ во вкладке %BOLD%"Ключи"%RESET%
echo      Бесплатный ключ: %CYAN%openrouter.ai%RESET%
echo.
echo   2. Для lip sync через VTube Studio:
echo      — Запусти VTube Studio
echo      — Настройки → API → включи %BOLD%"Start API"%RESET% ^(порт 8001^)
echo      — Перезапусти Monika.exe
echo.
echo   3. Спрайты Моники клади в папку %BOLD%sprites\%RESET%
echo      Имена файлов = эмоции: neutral.png, happy.png, sad.png...
echo.
echo   4. Для скримера положи %BOLD%screamer.mp4%RESET% в папку sprites\
echo      Для Юри: спрайты и screamer.mp4 в папку sprites\yuri\
echo      Для Сайори: спрайты и screamer.mp4 в папку sprites\sayori\
echo.
echo %PINK%%BOLD%  ══════════════════════════════════════════════════════════%RESET%
echo.

start "" "Monika.exe"
timeout /t 2 >nul
exit /b 0
