# Changelog

## 3.0.0 - 2026-12-09

Mudanças incompatíveis:

- `github_actions_runner`: `github_actions_runner_repository_url` deixa de ter
  default. O consumidor define a URL `https://github.com/<owner>[/<repo>]` em que
  o runner se registra; sem ela o role falha antes de alterar o host.
- `github_actions_runner`: o label `ansible-prod` sai do default. Os labels
  default passam a ser só `linux` e a arquitetura (`x64` ou `arm64`). Quem
  seleciona o runner por um label próprio o declara em
  `github_actions_runner_labels`.

O role não cita mais nenhum consumidor: a identidade do runner pertence a quem o
usa. Runners já registrados (`.runner` presente) não são registrados de novo.

## 2.0.0 - 2026-12-06

Mudanças incompatíveis:

- Sai o role `minio_artifacts`. O MinIO foi descomissionado e nenhum consumidor
  o usa mais.
- Sai a dependência `amazon.aws`, que só esse role usava.

Outras mudanças:

- As dependências passam a ter piso e teto de major: `ansible.posix`
  `>=2.2.2,<3.0.0` e `community.proxmox` `>=2.1.0,<3.0.0`.
- A CI instala as collections de um lock exato (`tools/ci/requirements.yml`) e
  falha se o conjunto instalado, com as transitivas, diferir dele.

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
