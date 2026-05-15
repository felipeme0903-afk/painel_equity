# ════════════════════════════════════════════════════════════════════
# Setup completo: autentica no GitHub e sobe o repo `painel-equity-b3`
#
# Como rodar:
#   1. Abra PowerShell NESTA pasta (clique direito → "Abrir no Terminal")
#   2. Se for primeira vez liberando script:  Set-ExecutionPolicy -Scope Process Bypass
#   3. Rode:  .\setup_github.ps1
# ════════════════════════════════════════════════════════════════════

# Adiciona gh ao PATH desta sessão (caso winget não tenha refrescado)
$env:PATH += ";C:\Program Files\GitHub CLI"

Write-Host ""
Write-Host "[1/4] Verificando gh CLI..." -ForegroundColor Cyan
gh --version
if ($LASTEXITCODE -ne 0) {
    Write-Host "gh nao encontrado. Instalando..." -ForegroundColor Yellow
    winget install --id GitHub.cli --silent --accept-source-agreements --accept-package-agreements
    $env:PATH += ";C:\Program Files\GitHub CLI"
}

Write-Host ""
Write-Host "[2/4] Login no GitHub (vai abrir o browser)..." -ForegroundColor Cyan
Write-Host "  - Escolha: GitHub.com"
Write-Host "  - HTTPS"
Write-Host "  - Y (autenticar git com credenciais GitHub)"
Write-Host "  - Login with a web browser"
Write-Host ""
gh auth status 2>$null
if ($LASTEXITCODE -ne 0) {
    gh auth login
}

Write-Host ""
Write-Host "[3/4] Configurando git local..." -ForegroundColor Cyan
# Pega user/email do GitHub e seta localmente (substitui o placeholder)
$ghUser  = gh api user --jq '.login'
$ghEmail = gh api user/emails --jq '.[] | select(.primary==true) | .email' 2>$null
if (-not $ghEmail) {
    $ghEmail = "$ghUser@users.noreply.github.com"
}
git config user.name $ghUser
git config user.email $ghEmail
Write-Host "  user.name  = $ghUser"
Write-Host "  user.email = $ghEmail"

# Amenda o primeiro commit com a identidade correta (era 'Felipe <felipe@local>')
Write-Host ""
Write-Host "  Reescrevendo autor do commit inicial com sua identidade GitHub..."
git commit --amend --reset-author --no-edit | Out-Null

Write-Host ""
Write-Host "[4/4] Criando repo no GitHub e fazendo push..." -ForegroundColor Cyan
gh repo create painel-equity-b3 `
    --public `
    --source=. `
    --remote=origin `
    --push `
    --description "Painel Streamlit para analise de acoes da B3 (tecnica, fundamental, valuation, GBM forecast)"

Write-Host ""
Write-Host "Pronto!" -ForegroundColor Green
Write-Host ""
$repoUrl = "https://github.com/$ghUser/painel-equity-b3"
Write-Host "Repositorio:   $repoUrl"
Write-Host "Clone HTTPS:   $repoUrl.git"
Write-Host ""
Write-Host "Proximos passos:"
Write-Host "  1. Instale Python 3.12 (python.org) se ainda nao tem"
Write-Host "  2. python -m venv .venv"
Write-Host "  3. .venv\Scripts\Activate.ps1"
Write-Host "  4. pip install -r requirements.txt"
Write-Host "  5. streamlit run app.py"
Write-Host ""
Write-Host "Para deploy publico gratis: share.streamlit.io -> conecta o repo"
