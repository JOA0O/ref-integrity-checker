@echo off
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1

cd /d "%~dp0"
echo [1/2] Building React + Vite frontend...
pushd frontend
call npm run build
if %ERRORLEVEL% NEQ 0 (
    popd
    echo 前端构建失败，请检查 Node.js 与 npm 依赖。
    pause
    exit /b 1
)
popd

echo [2/2] Packaging Windows 11 Fluent Desktop EXE...
python -m PyInstaller --noconfirm --clean --workpath "build" --distpath "dist" "RefIntegrityChecker.spec"
echo.
if %ERRORLEVEL% EQU 0 (
    echo 打包成功！输出文件在: %~dp0dist\RefIntegrityChecker-v2.0.0-win64.exe
) else (
    echo 打包失败，请检查上方错误信息。
)
pause
