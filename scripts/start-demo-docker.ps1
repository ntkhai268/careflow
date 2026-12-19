param([switch]$Build, [switch]$Rag, [switch]$CoreOnly, [switch]$Firebase)

$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
$localCompose = Join-Path $repoRoot 'docker/demo/compose.yml'
$demoCompose = Join-Path $repoRoot 'docker-compose.demo.yml'
$envFile = Join-Path $repoRoot 'local-dev/docker/local.env'
$ownerEnvFile = Join-Path $repoRoot 'local-dev/docker/owner-mtls.env'
foreach ($file in @($localCompose, $demoCompose, $envFile)) {
    if (-not (Test-Path -LiteralPath $file -PathType Leaf)) {
        throw "Missing local demo prerequisite: $file"
    }
}
if (-not (Test-Path -LiteralPath $ownerEnvFile)) {
    python (Join-Path $repoRoot 'scripts/provision-demo-owner-tls.py')
    if ($LASTEXITCODE -ne 0) { throw 'Could not provision local patient ownership mTLS.' }
}
python (Join-Path $repoRoot 'scripts/provision-demo-web-tls.py')
if ($LASTEXITCODE -ne 0) { throw 'Could not provision local web gateway TLS.' }
docker info --format '{{.ServerVersion}}' | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'Docker Desktop is not available.' }
$demoEnv = Join-Path $repoRoot 'local-dev/docker/demo.env'
if (-not (Test-Path -LiteralPath $demoEnv)) {
    $keys = foreach ($name in 'DB_PASSWORD','MQ_PASSWORD','JWT_SECRET') {
        "DEMO_${name}=" + [Convert]::ToHexString([Security.Cryptography.RandomNumberGenerator]::GetBytes(32))
    }
    Set-Content -LiteralPath $demoEnv -Value $keys -Encoding ascii
}
foreach ($area in 'identity','hospital_directory','patient','appointment','queue','notification','consultation','prescription','lab','emr','analytics','ai','ai_voice') {
    if (!(Test-Path -LiteralPath (Join-Path $repoRoot "local-dev/docker/demo-snapshot/$area.dump") -PathType Leaf)) {
        throw "Missing private demo snapshot for $area."
    }
}
$composeArgs = @('compose','-p','careflow-demo','--project-directory',(Join-Path $repoRoot 'local-dev'),'-f',$localCompose,'-f',$demoCompose)
$owners = docker ps --format '{{.Names}} {{.Label "com.docker.compose.project"}} {{.Ports}}'
if ($LASTEXITCODE) { throw 'Cannot check Docker ports.' }
$conflicts = $owners | Where-Object {
    $_ -notmatch '^\S+ careflow-demo ' -and $_ -match ':(3000|8761|808[0-9]|809[0-2])(-\d+)?->'
}
if ($conflicts) { throw "Demo ports in use by $conflicts" }
if ($Firebase) {
    $credentials = Join-Path $repoRoot 'secrets/firebase-service-account.json'
    $androidConfig = Join-Path $repoRoot 'frontend/patient-mobile/android/app/google-services.json'
    $project = (Get-Content -Raw -LiteralPath $credentials | ConvertFrom-Json).project_id
    $androidProject = (Get-Content -Raw -LiteralPath $androidConfig | ConvertFrom-Json).project_info.project_id
    if (-not $project -or $project -ne $androidProject) {
        throw 'Firebase projects must match for Android and notification service.'
    }
    $env:FIREBASE_PROJECT_ID = $project
    $env:FIREBASE_CREDENTIALS_FILE = $credentials.Replace('\', '/')
    $composeArgs += @('-f', (Join-Path $repoRoot 'docker-compose.firebase.yml'))
}
if (-not $CoreOnly) {
    $ragCompose = Join-Path $repoRoot 'docker-compose.demo-rag.yml'
    $aiKeyFile = Join-Path $repoRoot 'local-dev/secrets/ai-content.key'
    $hfHome = Join-Path $env:USERPROFILE '.cache/huggingface'
    foreach ($file in @($ragCompose, $aiKeyFile, $hfHome)) {
        if (-not (Test-Path -LiteralPath $file)) { throw "Missing local RAG prerequisite: $file" }
    }
    if ($Build) {
        docker build -f (Join-Path $repoRoot 'careflow-rag-inference/Dockerfile.demo') -t careflow-demo-rag-inference:local (Join-Path $repoRoot 'careflow-rag-inference')
    } else {
        docker image inspect careflow-demo-rag-inference:local *> $null
    }
    if ($LASTEXITCODE -ne 0) { throw 'RAG image not built. Run this launcher with -Build or use -CoreOnly.' }
    $env:CAREFLOW_DEMO_HF_HOME = $hfHome
    $env:CAREFLOW_DEMO_AI_CONTENT_KEY = (Get-Content -Raw -LiteralPath $aiKeyFile).Trim()
    $providerFile = Join-Path $repoRoot '.env'
    if (Test-Path -LiteralPath $providerFile) {
        foreach ($line in Get-Content -LiteralPath $providerFile) {
            if ($line -match '^\s*(DEEPSEEK_API_KEY|GEMINI_API_KEY)=(.*)$') {
                [Environment]::SetEnvironmentVariable($Matches[1], $Matches[2].Trim().Trim('"').Trim("'"), 'Process')
            }
        }
    }
    $composeArgs += @('-f', $ragCompose)
}
$composeArgs += @('--env-file', $envFile, '--env-file', $ownerEnvFile, '--env-file', $demoEnv, 'up', '-d', '--remove-orphans', '--wait', '--wait-timeout', '240')
if ($Build) { $composeArgs += '--build' } else { $composeArgs += '--no-build' }
docker @composeArgs
if ($LASTEXITCODE -ne 0) { throw 'Docker Compose did not start all services.' }
if (-not $CoreOnly) {
    $ragReady = $false
    for ($attempt = 0; $attempt -lt 60; $attempt++) {
        docker exec careflow-rag-inference python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8096/health', timeout=2)" *> $null
        if ($LASTEXITCODE -eq 0) { $ragReady = $true; break }
        Start-Sleep -Seconds 4
    }
    if (-not $ragReady) { throw 'RAG worker did not become ready; check docker logs careflow-rag-inference.' }
    Write-Host 'RAG worker is ready.'
}
$deadline = (Get-Date).AddMinutes(4)
$pending = @(8080..8092) + 3000
while ($pending.Count -and (Get-Date) -lt $deadline) {
    $pending = @(foreach ($port in $pending) {
        try {
            if ($port -eq 3000) {
                $null = Invoke-WebRequest 'http://localhost:3000/login' -TimeoutSec 4
            } elseif ((Invoke-RestMethod "http://127.0.0.1:$port/actuator/health" -TimeoutSec 4).status -ne 'UP') {
                $port
            }
        } catch { $port }
    })
    if ($pending.Count) { Start-Sleep -Seconds 3 }
}
if ($pending.Count) { throw "Demo services not ready on ports $pending" }
if (Get-Command adb -ErrorAction SilentlyContinue) {
    $online = @(adb devices | Select-String '^([^\s]+)\s+device\s*$' | ForEach-Object { $_.Matches[0].Groups[1].Value })
    if ($online.Count -eq 1) {
        adb -s $online[0] reverse tcp:8080 tcp:8080 | Out-Null
        if ($LASTEXITCODE -eq 0) { Write-Host 'USB gateway forwarding enabled on port 8080.' }
    } elseif ($online.Count -gt 1) {
        Write-Host 'Multiple Android devices are connected; configure adb reverse for the desired device.'
    }
}
Write-Host 'Web: http://localhost:3000  Gateway: http://127.0.0.1:8080'
Write-Host 'Project careflow-demo uses isolated demo_* databases.'
