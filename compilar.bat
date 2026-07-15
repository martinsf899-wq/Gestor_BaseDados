@echo off
REM Script para compilar gestor_database.py para EXE
REM Execute este script como Administrador

echo.
echo ======================================
echo COMPILADOR DE GESTOR DATABASE
echo ======================================
echo.

REM Verificar se PyInstaller está instalado
python -m pip show pyinstaller >nul 2>&1
if %errorlevel% neq 0 (
    echo [AVISO] PyInstaller não está instalado!
    echo Instalando PyInstaller...
    python -m pip install pyinstaller
)

echo.
echo [PASSO 1/3] Limpando compilações anteriores...
rmdir /s /q build 2>nul
rmdir /s /q dist 2>nul
del gestor_database.spec 2>nul

echo [PASSO 2/3] Compilando aplicação...
python -m PyInstaller ^
    --onefile ^
    --windowed ^
    --name "Gestor Database" ^
    --add-data "README.md:." ^
    gestor_database.py

echo.
echo [PASSO 3/3] Finalizando...

if exist "dist\Gestor Database.exe" (
    echo.
    echo ======================================
    echo [SUCESSO] Compilação Concluída!
    echo ======================================
    echo.
    echo O ficheiro EXE foi criado em:
    echo dist\Gestor Database.exe
    echo.
    echo Pode executá-lo diretamente duplo-clicando!
    echo.
    pause
) else (
    echo.
    echo [ERRO] A compilação falhou!
    echo Verifique se gestor_database.py existe na mesma pasta
    echo.
    pause
)
