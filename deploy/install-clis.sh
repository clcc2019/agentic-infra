#!/usr/bin/env bash

set -euo pipefail

: "${KUBECTL_VERSION:?KUBECTL_VERSION is required}"
: "${HELM_VERSION:?HELM_VERSION is required}"
: "${ARGOCD_VERSION:?ARGOCD_VERSION is required}"
install_dir="${INSTALL_DIR:-/usr/local/bin}"
install -d -m 0755 "$install_dir"

architecture="$(dpkg --print-architecture)"
case "$architecture" in
    amd64 | arm64) ;;
    *)
        echo "Unsupported architecture: $architecture" >&2
        exit 1
        ;;
esac

download_dir="$(mktemp -d)"
trap 'rm -rf -- "$download_dir"' EXIT
cd "$download_dir"

kubectl_asset="kubectl"
kubectl_base="https://dl.k8s.io/release/${KUBECTL_VERSION}/bin/linux/${architecture}"
curl -fsSLO "${kubectl_base}/${kubectl_asset}"
kubectl_checksum="$(curl -fsSL "${kubectl_base}/${kubectl_asset}.sha256")"
echo "${kubectl_checksum}  ${kubectl_asset}" | sha256sum --check --status
install -m 0755 "$kubectl_asset" "$install_dir/kubectl"

helm_asset="helm-${HELM_VERSION}-linux-${architecture}.tar.gz"
curl -fsSLO "https://get.helm.sh/${helm_asset}"
curl -fsSLO "https://get.helm.sh/${helm_asset}.sha256sum"
sha256sum --check --status "${helm_asset}.sha256sum"
tar -xzf "$helm_asset"
install -m 0755 "linux-${architecture}/helm" "$install_dir/helm"

argocd_asset="argocd-linux-${architecture}"
argocd_base="https://github.com/argoproj/argo-cd/releases/download/${ARGOCD_VERSION}"
curl -fsSLO "${argocd_base}/${argocd_asset}"
curl -fsSLO "${argocd_base}/cli_checksums.txt"
awk -v asset="$argocd_asset" '$2 == asset { print }' cli_checksums.txt | sha256sum --check --status
install -m 0755 "$argocd_asset" "$install_dir/argocd"
