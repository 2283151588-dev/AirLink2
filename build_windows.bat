@echo off
chcp 65001 >nul
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
 echo 请先安装 Python 3.10+，并勾选 Add Python to PATH。
 pause
 exit /b 1
)
py -m pip install -r requirements.txt
py -m pip install pyinstaller
if errorlevel 1 (
 echo 安装依赖失败，请检查网络。
 pause
 exit /b 1
)
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
py -m PyInstaller --noconfirm --clean --onefile --console --name AirLink --add-data "templates;templates" --collect-all qrcode --collect-all PIL app.py
if errorlevel 1 (
 echo EXE 编译失败，请把本窗口错误信息发回。
 pause
 exit /b 1
)
echo.
echo 编译成功：dist\AirLink.exe
echo 把 AirLink.exe 复制到一个文件夹中运行。
echo 共享文件放入同目录的 AirLink_共享文件 文件夹。
pause
