@echo off
title Instalador Oficial - POS Comercial V2 Pro MZ
echo Instalando dependencias do sistema...
pip install streamlit pandas openpyxl qrcode[pil] -q
set "DEST=%~dp0"
set "DESK=%USERPROFILE%\Desktop"
powershell -NoProfile -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut('%DESK%\Abrir POS Comercial Pro.lnk'); $s.TargetPath = 'cmd.exe'; $s.Arguments = '/c cd /d \"%DEST%\" && start \"\" http://localhost:8515 && python -m streamlit run pos_v2_mobile.py --server.port 8515 --server.address 0.0.0.0 --server.headless true'; $s.WorkingDirectory = '%DEST%'; $s.IconLocation = 'shell32.dll,43'; $s.Save()"
echo.
echo Instalacao concluida! Atalho "Abrir POS Comercial Pro" criado na Area de Trabalho!
pause