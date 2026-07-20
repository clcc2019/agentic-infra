# K3s Configuration Options Reference

## Server Config (/etc/rancher/k3s/config.yaml)

```yaml
# Network
flannel-backend: vxlan          # vxlan/host-gw/wireguard-native/none
cluster-cidr: 10.42.0.0/16      # Pod CIDR
service-cidr: 10.43.0.0/16      # Service CIDR
cluster-dns: 10.43.0.10         # CoreDNS IP
cluster-domain: cluster.local  # Cluster domain

# TLS
tls-san:                         # API Server extra SAN
  - my-domain.com
  - 10.0.0.100

# Storage
data-dir: /var/lib/rancher/k3s   # Data directory
default-local-storage-path: /opt/local-path-provisioner  # Local storage path

# High Availability
cluster-init: true               # Enable embedded etcd
etcd-snapshot-schedule-cron: "0 */6 * * *"
etcd-snapshot-retention: 5

# Component disable
disable:
  - traefik                       # Disable Traefik
  - servicelb                     # Disable ServiceLB
  - local-storage                 # Disable local storage

# Kubelet
kubelet-arg:
  - "max-pods=110"
  - "eviction-hard=memory.available<500Mi,nodefs.available<10%"

# API Server
kube-apiserver-arg:
  - "audit-log-path=/var/log/k3s-audit.log"
  - "audit-log-maxage=30"
```

## Install Environment Variables

| Variable | Description |
|----------|-------------|
| `INSTALL_K3S_VERSION` | Specify version (v1.28.5+k3s1) |
| `INSTALL_K3S_CHANNEL` | Channel (stable/latest/v1.28) |
| `INSTALL_K3S_EXEC` | Override server/agent command |
| `INSTALL_K3S_SKIP_DOWNLOAD` | Skip download, use local binary |
| `K3S_URL` | Server URL (for agent join) |
| `K3S_TOKEN` | Node Token |
| `K3S_NODE_NAME` | Custom node name |
| `K3S_KUBECONFIG_MODE` | kubeconfig permissions |

## Port Requirements

| Port | Protocol | Direction | Description |
|------|----------|-----------|-------------|
| 6443 | TCP | Server | K8s API |
| 10250 | TCP | All | kubelet metrics |
| 8472 | UDP | All | Flannel VXLAN |
| 51820 | UDP | All | Flannel WireGuard |
| 2379-2380 | TCP | Server | etcd (HA mode) |
