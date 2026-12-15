param([switch]$Build, [switch]$Rag, [switch]$CoreOnly, [switch]$Firebase)

$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
$localCompose = Join-Path $repoRoot 'local-dev/docker-compose.local.yml'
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
foreach ($container in @('careflow-postgres', 'careflow-rabbitmq')) {
    $state = docker inspect --format '{{.State.Running}}' $container 2>$null
    if ($LASTEXITCODE -ne 0) { throw "Required infrastructure container not found: $container" }
    if ($state -ne 'true') {
        docker start $container | Out-Null
        if ($LASTEXITCODE -ne 0) { throw "Could not start $container" }
    }
}
$ready = $false
for ($attempt = 0; $attempt -lt 30; $attempt++) {
    docker exec careflow-postgres pg_isready -U careflow -d postgres 2>$null | Out-Null
    if ($LASTEXITCODE -eq 0) { $ready = $true; break }
    Start-Sleep -Seconds 2
}
if (-not $ready) { throw 'PostgreSQL did not become ready.' }
$areas = @('identity', 'hospital_directory', 'patient', 'appointment', 'queue', 'notification', 'consultation', 'prescription', 'emr', 'lab', 'analytics')
foreach ($area in $areas) {
    $database = "cfdemo_1213_$area"
    $found = docker exec careflow-postgres psql -U careflow -d postgres -Atc "SELECT 1 FROM pg_database WHERE datname='$database'"
    if ($LASTEXITCODE -ne 0 -or $found -ne '1') { throw "Demo database missing or unavailable: $database. No database was reset." }
}
$composeArgs = @('compose', '-f', $localCompose, '-f', $demoCompose)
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
if ($CoreOnly) {
    $ragRunning = docker inspect --format '{{.State.Running}}' careflow-rag-inference 2>$null
    if ($LASTEXITCODE -eq 0 -and $ragRunning -eq 'true') {
        docker stop careflow-rag-inference | Out-Null
        if ($LASTEXITCODE -ne 0) { throw 'Could not stop the RAG worker.' }
    }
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
$composeArgs += @('--env-file', $envFile, '--env-file', $ownerEnvFile, 'up', '-d')
if ($Build) { $composeArgs += '--build' } else { $composeArgs += '--no-build' }
docker @composeArgs
if ($LASTEXITCODE -ne 0) { throw 'Docker Compose did not start all services.' }
if (-not $CoreOnly) {
    $ragReady = $false
    for ($attempt = 0; $attempt -lt 60; $attempt++) {
        docker exec careflow-rag-inference python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8096/health', timeout=2)" *> $null
        if ($LASTEXITCODE -eq 0) { $ragReady = $true; break }
        Start-Sleep -Seconds 2
    }
    if (-not $ragReady) { throw 'RAG worker did not become ready; check docker logs careflow-rag-inference.' }
    Write-Host 'RAG worker is ready.'
}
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
Write-Host 'Only the isolated cfdemo_1213_* databases are configured for this demo.'
