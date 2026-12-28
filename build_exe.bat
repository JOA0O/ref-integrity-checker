@echo off
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1

cd /d "%~dp0"
python -m PyInstaller --noconfirm --clean --workpath "build" --distpath "dist" "RefIntegrityChecker.spec"
echo.
if %ERRORLEVEL% EQU 0 (
    echo 打包成功！输出文件在: %~dp0dist\RefIntegrityChecker-v1.1.0-win64.exe
) else (
    echo 打包失败，请检查上方错误信息。
)
pause
