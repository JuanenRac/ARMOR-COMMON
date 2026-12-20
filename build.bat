@echo off
REM Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
REM GPL-3.0-or-later - see LICENSE
REM A.R.M.O.R. project incremental release launcher. GPL-3.0-or-later.
call "%~dp0scripts\armor-project.bat" build "%~dp0."
exit /b %ERRORLEVEL%
