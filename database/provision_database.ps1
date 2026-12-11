<#
.SYNOPSIS
    Automated MySQL 8.0 Provisioning Script for Smart Farm IoT System.
.DESCRIPTION
    Provisions 'smart_farming_db' and dedicated application user with credentials
    read directly from the project's .env file. Initializes 9 tables and baseline seeds.
    Must be executed with administrative MySQL root privileges.
.PARAMETER RootPassword
    Optional root password. If omitted, prompts securely.
.PARAMETER RootUser
    Administrative user (default: 'root').
.PARAMETER MySqlBinPath
    Path to mysql.exe client. Automatically detected if omitted.
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\database\provision_database.ps1
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\database\provision_database.ps1 -RootPassword "MyRootPass"
#>
[CmdletBinding()]
param (
    [Parameter(Mandatory=$false)]
    [string]$RootPassword,

    [Parameter(Mandatory=$false)]
    [string]$RootUser = "root",

    [Parameter(Mandatory=$false)]
    [string]$MySqlBinPath = "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe"
)

$ErrorActionPreference = "Stop"

Write-Host "======================================================================" -ForegroundColor Cyan
Write-Host " Smart Farm IoT System - MySQL 8.0 Provisioning Script" -ForegroundColor Cyan
Write-Host "======================================================================" -ForegroundColor Cyan

# 1. Locate MySQL CLI client
if (-not (Test-Path $MySqlBinPath)) {
    $cmd = Get-Command mysql.exe -ErrorAction SilentlyContinue
    if ($cmd) {
        $MySqlBinPath = $cmd.Source
    } else {
        Write-Error "Could not find mysql.exe at '$MySqlBinPath' or in system PATH. Install MySQL 8.0."
        exit 1
    }
}
Write-Host "Found MySQL Client: $MySqlBinPath" -ForegroundColor Green

# 2. Load Configuration from .env
$projectRoot = Split-Path -Parent $PSScriptRoot
$envFile = Join-Path $projectRoot ".env"

$dbUser = "smart_farm_user"
$dbPassword = ""
$dbName = "smart_farming_db"
$dbPort = 3306

if (Test-Path $envFile) {
    Get-Content $envFile | ForEach-Object {
        $line = $_.Trim()
        if ($line -and -not $line.StartsWith("#") -and $line.Contains("=")) {
            $parts = $line.Split("=", 2)
            $k = $parts[0].Trim()
            $v = $parts[1].Trim().Trim('"').Trim("'")
            if ($k -eq "DB_USER") { $dbUser = $v }
            elseif ($k -eq "DB_PASSWORD") { $dbPassword = $v }
            elseif ($k -eq "DB_NAME") { $dbName = $v }
            elseif ($k -eq "DB_PORT") { [int]::TryParse($v, [ref]$dbPort) | Out-Null }
        }
    }
} else {
    Write-Warning ".env file not found at '$envFile'. Using defaults."
}

if (-not $dbPassword) {
    Write-Error "DB_PASSWORD is empty in .env. Please configure a secure password in .env."
    exit 1
}

# 3. Prompt for Root Password if not supplied
$rootPassPlain = $RootPassword
if ([string]::IsNullOrEmpty($rootPassPlain)) {
    $securePass = Read-Host "Please enter your MySQL root password" -AsSecureString
    $bstr = [System.Runtime.InteropServices.Marshal]::SecureStringToBSTR($securePass)
    $rootPassPlain = [System.Runtime.InteropServices.Marshal]::PtrToStringAuto($bstr)
}

# Helper function to invoke mysql.exe safely using ProcessStartInfo and StandardInput
function Invoke-MySql {
    param (
        [string]$User,
        [string]$Password,
        [string]$HostName,
        [int]$Port,
        [string]$Database,
        [string]$SqlContent
    )

    $pInfo = New-Object System.Diagnostics.ProcessStartInfo
    $pInfo.FileName = $MySqlBinPath

    $argList = @("-u", $User)
    if ($HostName) {
        $argList += @("-h", $HostName)
    }
    if ($Port -gt 0) {
        $argList += @("-P", $Port.ToString())
    }
    if ($Database) {
        $argList += $Database
    }
    $argList += "--default-character-set=utf8mb4"

    $pInfo.Arguments = ($argList -join " ")
    $pInfo.RedirectStandardInput = $true
    $pInfo.RedirectStandardOutput = $true
    $pInfo.RedirectStandardError = $true
    $pInfo.UseShellExecute = $false
    $pInfo.CreateNoWindow = $true

    if (-not [string]::IsNullOrEmpty($Password)) {
        $pInfo.EnvironmentVariables["MYSQL_PWD"] = $Password
    }

    $p = [System.Diagnostics.Process]::Start($pInfo)
    $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
    $writer = New-Object System.IO.StreamWriter($p.StandardInput.BaseStream, $utf8NoBom)
    $writer.Write($SqlContent)
    $writer.Flush()
    $writer.Close()

    $stdout = $p.StandardOutput.ReadToEnd()
    $stderr = $p.StandardError.ReadToEnd()
    $p.WaitForExit()

    # Sanitize any passwords in error strings
    if ($stderr) {
        if (-not [string]::IsNullOrEmpty($rootPassPlain)) {
            $stderr = $stderr -replace [regex]::Escape($rootPassPlain), '***'
        }
        if (-not [string]::IsNullOrEmpty($dbPassword)) {
            $stderr = $stderr -replace [regex]::Escape($dbPassword), '***'
        }
    }

    return [PSCustomObject]@{
        ExitCode = $p.ExitCode
        StdOut   = $stdout
        StdErr   = $stderr
    }
}

# 4. Step 1: Provision Database and Least-Privilege Application User
Write-Host "`nStep 1: Provisioning database '$dbName' and user '$dbUser'..." -ForegroundColor Yellow

$setupSql = @"
CREATE DATABASE IF NOT EXISTS ``$dbName``
    DEFAULT CHARACTER SET utf8mb4
    DEFAULT COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS '$dbUser'@'localhost'
    IDENTIFIED WITH caching_sha2_password BY '$dbPassword';
ALTER USER '$dbUser'@'localhost'
    IDENTIFIED WITH caching_sha2_password BY '$dbPassword';

CREATE USER IF NOT EXISTS '$dbUser'@'127.0.0.1'
    IDENTIFIED WITH caching_sha2_password BY '$dbPassword';
ALTER USER '$dbUser'@'127.0.0.1'
    IDENTIFIED WITH caching_sha2_password BY '$dbPassword';

CREATE USER IF NOT EXISTS '$dbUser'@'%'
    IDENTIFIED WITH caching_sha2_password BY '$dbPassword';
ALTER USER '$dbUser'@'%'
    IDENTIFIED WITH caching_sha2_password BY '$dbPassword';

GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, DROP, INDEX, ALTER, REFERENCES, LOCK TABLES
    ON ``$dbName``.* TO '$dbUser'@'localhost';

GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, DROP, INDEX, ALTER, REFERENCES, LOCK TABLES
    ON ``$dbName``.* TO '$dbUser'@'127.0.0.1';

GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, DROP, INDEX, ALTER, REFERENCES, LOCK TABLES
    ON ``$dbName``.* TO '$dbUser'@'%';

FLUSH PRIVILEGES;
"@

$rootRes = Invoke-MySql -User $RootUser -Password $rootPassPlain -HostName "127.0.0.1" -Port $dbPort -Database "" -SqlContent $setupSql

if ($rootRes.ExitCode -ne 0) {
    # If 127.0.0.1 failed, retry root via localhost socket
    $rootRes = Invoke-MySql -User $RootUser -Password $rootPassPlain -HostName "localhost" -Port $dbPort -Database "" -SqlContent $setupSql
}

if ($rootRes.ExitCode -ne 0) {
    Write-Error "Failed to execute user provisioning as '$RootUser'. Check root password.`n$($rootRes.StdErr)"
    exit $rootRes.ExitCode
}

Write-Host "Database '$dbName' and application user '$dbUser' provisioned successfully!" -ForegroundColor Green

# 5. Step 2: Initialize Schema and Baseline Seeds as application user
Write-Host "`nStep 2: Initializing Schema & Seed Data as application user '$dbUser'..." -ForegroundColor Yellow
$schemaSqlPath = Join-Path $PSScriptRoot "schema.sql"
if (-not (Test-Path $schemaSqlPath)) {
    Write-Error "Schema file not found at '$schemaSqlPath'."
    exit 1
}

$schemaContent = Get-Content $schemaSqlPath -Raw -Encoding UTF8
$schemaRes = Invoke-MySql -User $dbUser -Password $dbPassword -HostName "127.0.0.1" -Port $dbPort -Database $dbName -SqlContent $schemaContent

if ($schemaRes.ExitCode -ne 0) {
    # Retry on localhost
    $schemaRes = Invoke-MySql -User $dbUser -Password $dbPassword -HostName "localhost" -Port $dbPort -Database $dbName -SqlContent $schemaContent
}

if ($schemaRes.ExitCode -ne 0) {
    Write-Error "Failed to apply schema as '$dbUser'.`n$($schemaRes.StdErr)"
    exit $schemaRes.ExitCode
}

Write-Host "Schema and initial seed data applied successfully!" -ForegroundColor Green

# 6. Step 3: Verification Query
Write-Host "`nStep 3: Verifying Database Tables and Seed Data..." -ForegroundColor Yellow
$verifySql = "SHOW TABLES IN ``$dbName``; SELECT COUNT(*) AS species_count FROM species;"
$verifyRes = Invoke-MySql -User $dbUser -Password $dbPassword -HostName "127.0.0.1" -Port $dbPort -Database $dbName -SqlContent $verifySql

if ($verifyRes.ExitCode -eq 0 -and $verifyRes.StdOut) {
    Write-Host $verifyRes.StdOut -ForegroundColor Cyan
}

Write-Host "======================================================================" -ForegroundColor Green
Write-Host " MySQL Provisioning Complete! Real Persistence Activated." -ForegroundColor Green
Write-Host "======================================================================" -ForegroundColor Green
exit 0
