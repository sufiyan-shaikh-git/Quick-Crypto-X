@echo off
py -3.13 -m pip install -r requirements.txt
py -3.13 -m PyInstaller --noconfirm --onefile --windowed --name QuickCryptoX --icon resources\icons\app.ico --add-data "resources;resources" main.py
py -3.13 -m PyInstaller --noconfirm --onefile --console --name qc --icon resources\icons\app.ico cli.py
echo.
echo Built: dist\QuickCryptoX.exe (app)  and  dist\qc.exe (command line)
pause
