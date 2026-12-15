$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
$ragRunning = docker inspect --format '{{.State.Running}}' careflow-rag-inference 2>$null
if ($LASTEXITCODE -eq 0 -and $ragRunning -eq 'true') {
    docker stop careflow-rag-inference | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'Could not stop the RAG worker.' }
}
docker compose -f (Join-Path $repoRoot 'local-dev/docker-compose.local.yml') -f (Join-Path $repoRoot 'docker-compose.demo.yml') --env-file (Join-Path $repoRoot 'local-dev/docker/local.env') --env-file (Join-Path $repoRoot 'local-dev/docker/owner-mtls.env') stop
if ($LASTEXITCODE -ne 0) { throw 'Could not stop the demo services.' }
Write-Host 'Demo services stopped. Database volumes are preserved.'
