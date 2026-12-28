@echo off
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1

if "%~1"=="" (
    echo 用法：请将要核查的 PDF / DOCX / TXT 文件或文件夹直接拖拽到本脚本图标上！
    echo.
    echo 或在命令行运行：
    echo   python "%~dp0check_refs.py" "你的论文.pdf"
    pause
    exit /b 1
)

python "%~dp0check_refs.py" "%~1"
echo.
pause
