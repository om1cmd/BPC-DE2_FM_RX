@ECHO OFF

pushd %~dp0

REM Command file for Sphinx documentation
REM Usage:  make html      (output in build\html)
REM         make clean

if "%SPHINXBUILD%" == "" (
	set SPHINXBUILD=sphinx-build
)
set SOURCEDIR=.
set BUILDDIR=build

%SPHINXBUILD% >NUL 2>NUL
if errorlevel 9009 (
	echo.
	echo.The 'sphinx-build' command was not found. Install the requirements
	echo.with 'pip install -r requirements.txt' or set the SPHINXBUILD
	echo.environment variable to the full path of the 'sphinx-build' executable.
	echo.
	exit /b 1
)

if "%1" == "" goto help

%SPHINXBUILD% -M %1 %SOURCEDIR% %BUILDDIR% %SPHINXOPTS% %O%
goto end

:help
%SPHINXBUILD% -M help %SOURCEDIR% %BUILDDIR% %SPHINXOPTS% %O%

:end
popd
