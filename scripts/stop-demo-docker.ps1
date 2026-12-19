$ErrorActionPreference = 'Stop'
$ids = @(docker ps -q --filter 'label=com.docker.compose.project=careflow-demo')
if ($LASTEXITCODE) { throw 'Docker unavailable.' }
if ($ids.Count) {
    docker stop $ids
    if ($LASTEXITCODE) { throw 'Failed to stop demo.' }
}
Write-Host 'CareFlow demo stopped. Volumes preserved.'
