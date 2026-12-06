# Changelog

## 1.0.1 - 2026-12-06

- `network_router`: registros DNS de host exatos (`network_router_dns_host_records`)
  com validação estrita do schema, dos rótulos e dos octetos IPv4. Os defaults
  vazios não mudam a saída renderizada. Portado de VINIClUS/infra-ansible#51,
  mergeado no infra-ansible depois da extração.

## 1.0.0 - 2026-12-06

Primeira versão. Os 22 roles genéricos saem do `infra-ansible` (main em
`1aaeef3`) sem mudança de comportamento, com o histórico preservado:

- base: `common_base`, `ssh_hardening`, `firewall_base`, `container_runtime`,
  `backup_client`, `monitoring_agent`, `github_actions_runner`,
  `cloudinit_guest`, `minio_artifacts`, `cloudflare_access_application`;
- Proxmox: `proxmox_backup_storage`, `proxmox_change_guard`,
  `proxmox_firewall`, `proxmox_guest_network`, `proxmox_guest_nic`,
  `proxmox_guest_routes`, `proxmox_lxc_guest`, `proxmox_node_routes`,
  `proxmox_readonly`, `proxmox_router_vm`, `proxmox_sdn`, `network_router`.
