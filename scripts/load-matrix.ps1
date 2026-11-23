param([Parameter(Mandatory=$true)][string]$BaseUrl, [switch]$ObserveCluster)
$ErrorActionPreference = 'Stop'
$loadArgs = @('scripts/load_docker.py', '--base-url', $BaseUrl)
if ($ObserveCluster) { $loadArgs += '--observe-cluster' }
python @loadArgs
if ($LASTEXITCODE -ne 0) { throw 'Mindestens ein Lastfall fehlgeschlagen. Siehe artifacts/load.' }
