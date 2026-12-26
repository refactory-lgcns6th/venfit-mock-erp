#Requires -Version 7
<#
로컬 kind 클러스터 mock-erp 에 두 mock ERP 를 Argo CD 로 띄운다. mock_companies 어디서 실행해도 된다.
  .\deploy\local-up.ps1                       클러스터 + Argo CD + 앱 2개 (빈 ERP: 회사 + 관리자 계정)
  .\deploy\local-up.ps1 -Demo                 시연 데이터를 넣어 시작 (서비스 PVC 가 비어 있을 때만 들어감)
  .\deploy\local-up.ps1 -Revision feature/x   Argo CD 가 볼 브랜치 (기본 main)
  .\deploy\local-up.ps1 -ImagesOnly           코드를 고친 뒤: 이미지 다시 빌드·load, 파드 재시작
  지우기: kind delete cluster --name mock-erp
주소는 compose·run.py 와 같다: VDF 8100(직원)/8101(Ven:Fit), 도담 8200/8201.
#>
param([switch]$Demo, [switch]$ImagesOnly, [string]$Revision = "main")
$ErrorActionPreference = "Stop"
$PSNativeCommandUseErrorActionPreference = $true
Set-Location (Split-Path $PSScriptRoot)
$cluster = "mock-erp"
$argocd = "v3.6.4"  # argocd CLI 와 같은 버전으로 고정
$services = "vdf-master vdf-purchase vdf-mail vdf-gateway vdf-web dodam-master dodam-purchase dodam-receiving dodam-gateway dodam-web".Split(" ")

if ((kind get clusters) -notcontains $cluster) { kind create cluster --config deploy/kind/cluster.yaml }
docker compose build
# 이미지를 노드에 넣는다. kind load docker-image 는 Docker Desktop 의 containerd 이미지 저장소에서
# 멀티 아키텍처 이미지(kafka)를 넣다가 실패하므로, 한 플랫폼만 tar 로 저장해 노드의 containerd 로 가져온다.
$node = "$cluster-control-plane"
$tar = "mock-erp-images.tar"
Push-Location ([IO.Path]::GetTempPath())
docker save --platform "linux/$(docker version --format '{{.Server.Arch}}')" -o $tar apache/kafka:3.9.1 @($services | ForEach-Object { "mock-erp/${_}:dev" })
docker cp $tar "${node}:/var/tmp/$tar"  # 노드의 /tmp 는 tmpfs 라 docker cp 로 넣은 파일이 보이지 않는다
docker exec $node ctr -n k8s.io images import --snapshotter=overlayfs "/var/tmp/$tar"
docker exec $node rm "/var/tmp/$tar"
Remove-Item $tar
Pop-Location

if ($ImagesOnly) {
    foreach ($ns in "mock-vdf", "mock-dodam") { kubectl -n $ns rollout restart deployment }
    return
}

kubectl create namespace argocd --dry-run=client -o yaml | kubectl apply -f -
kubectl apply -n argocd --server-side --force-conflicts -f "https://raw.githubusercontent.com/argoproj/argo-cd/$argocd/manifests/install.yaml"
kubectl -n argocd rollout status deployment/argocd-server --timeout=600s
kubectl -n argocd rollout status statefulset/argocd-application-controller --timeout=600s
# 브랜치와 시연 데이터는 Application 에 적어서 만든다(selfHeal 이 클러스터 안 ConfigMap 수정을 되돌리므로).
# 만들고 나서 고치면 첫 sync 가 시연 데이터 없이 DB 를 만들 수 있어서, 고친 Application 을 한 번에 적용한다.
$patch = Join-Path ([IO.Path]::GetTempPath()) "mock-erp-app-patch.json"
foreach ($c in "vdf", "dodam") {
    $kustomize = $null
    if ($Demo) { $kustomize = @{ patches = @(@{ target = @{ kind = "ConfigMap"; name = "erp-env" }; patch = "- {op: replace, path: /data/$($c.ToUpper())_SEED, value: '1'}" }) } }
    @{ spec = @{ source = @{ targetRevision = $Revision; kustomize = $kustomize } } } | ConvertTo-Json -Depth 8 | Set-Content -Encoding utf8 $patch
    kubectl patch --local -f "deploy/argocd/$c.yaml" --type merge --patch-file $patch -o yaml | kubectl apply -f -
}
foreach ($c in "vdf", "dodam") {
    kubectl -n argocd wait "application/mock-$c" --for=jsonpath='{.status.health.status}'=Healthy --timeout=900s
}

$pw = kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath="{.data.password}"
Write-Host ""
Write-Host "VDF디스플레이  직원용 http://127.0.0.1:8100   Ven:Fit http://127.0.0.1:8101/api"
Write-Host "도담푸드        직원용 http://127.0.0.1:8200   Ven:Fit http://127.0.0.1:8201/erp"
Write-Host "Argo CD         kubectl -n argocd port-forward svc/argocd-server 8080:443  ->  https://localhost:8080"
Write-Host "                admin / $([Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($pw)))"
