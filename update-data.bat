@echo off
rem One-click data refresh for Windows. Run from this folder.
rem 1. Collects the latest Arena benchmarks and OpenRouter model data.
rem 2. Builds release\data.js with the unchanged pipeline.
rem 3. Compares the new snapshot with the previous one (update gate).
rem docs\data.js is only replaced after you approve the review.
cd /d "%~dp0"
python -m pip install -q -r requirements.txt || goto :error
if exist data\arena-staging.json copy /y data\arena-staging.json data\arena-staging.prev.json >nul
python update_data.py --output release\data.js || goto :error
python check_update.py data\arena-staging.prev.json data\arena-staging.json --report update-review.json
if %errorlevel%==0 (
  copy /y release\data.js docs\data.js >nul
  echo Update gate passed. docs\data.js replaced.
) else (
  echo New models need your review: open update-review.json.
  echo If they look right, run: copy /y release\data.js docs\data.js
)
pause
exit /b 0
:error
echo Update failed. The previous docs\data.js is unchanged.
pause
exit /b 1
