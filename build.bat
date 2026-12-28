@echo off
cd /d "%~dp0"
rem Build into build\out: dist\Aptimizer holds user Backups and must not be wiped.
python -m PyInstaller --noconfirm --clean --onedir --windowed --noupx --name Aptimizer ^
  --icon "%~dp0aptimizer.ico" --version-file "%~dp0version_info.txt" ^
  --add-data "%~dp0aptimizer\assets;aptimizer\assets" ^
  --add-data "%~dp0LICENSE;." --add-data "%~dp0AI-NOTICE.md;." ^
  --specpath build --workpath build --distpath build\out main.py || exit /b 1
powershell -NoProfile -Command "Compress-Archive -Path build\out\Aptimizer -DestinationPath Aptimizer.zip -Force" || exit /b 1
if not exist dist\Aptimizer mkdir dist\Aptimizer
copy /y build\out\Aptimizer\Aptimizer.exe dist\Aptimizer\ >nul || goto locked
robocopy build\out\Aptimizer\_internal dist\Aptimizer\_internal /MIR /R:2 /W:2 /NFL /NDL /NJH /NJS
if errorlevel 8 goto locked
echo Done.
exit /b 0
:locked
echo Could not update dist\Aptimizer - close Aptimizer and run build.bat again. Aptimizer.zip is ready.
exit /b 1
