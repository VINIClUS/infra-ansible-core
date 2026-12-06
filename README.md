# viniclus.infra_core

Collection Ansible com os roles genéricos de base Linux e Proxmox que antes
viviam no [`infra-ansible`](https://github.com/VINIClUS/infra-ansible). Repos de
domínio (infra-ansible, personal-ansible e as extrações futuras de samba e
esusdata) consomem estes roles por `requirements.yml`, fixando uma tag, em vez
de copiar código.

Este repositório não guarda inventário, segredos nem playbooks de produção. Os
defaults continuam inertes: todo role que altera estado exige habilitação
explícita, `--limit` e a tag do próprio role, como antes da extração.

## Consumo

```yaml
# requirements.yml do consumidor
collections:
  - name: https://github.com/VINIClUS/infra-ansible-core.git
    type: git
    version: 2.0.0
```

```bash
ansible-galaxy collection install -r requirements.yml -p .ansible/collections
```

```yaml
# playbook do consumidor
- name: Reconcile path-scoped Cloudflare Access
  hosts: localhost
  connection: local
  gather_facts: false
  roles:
    - role: viniclus.infra_core.cloudflare_access_application
      tags: [cloudflare_access_application]
```

Regras do consumo:

- Use a forma `name: <URL git>` com `type: git`. A forma `name: viniclus.infra_core`
  com `source:` faz o `ansible-galaxy` pular a instalação quando já existe uma
  versão local, e o consumidor fica com código velho sem aviso.
- `version` é a tag `X.Y.Z`, sem prefixo `v`. Ela é igual à versão do
  `galaxy.yml` (o release recusa tags que não batem), então o consumidor pode
  conferir a versão instalada no `MANIFEST.json`.
- Mantenha as tags dos playbooks com o nome curto do role (`common_base`, não o
  FQCN). Os roles que alteram estado conferem `ansible_run_tags` contra esse
  nome curto.
- As dependências do `galaxy.yml` (`ansible.posix` e `community.proxmox`) são
  faixas com piso e teto de major. Para builds reprodutíveis, o consumidor fixa
  cada uma, e as transitivas, em versão exata no próprio `requirements.yml`.
  As versões validadas pela CI estão em `tools/ci/requirements.yml`.

## Roles

| Role | Função |
|---|---|
| `common_base` | Contrato de base Linux: timezone e gerenciamento de pacotes |
| `ssh_hardening` | Valida a intenção de hardening SSH, sem escrever configuração |
| `firewall_base` | Guarda de firewall: valida a intenção, sem aplicar regras |
| `container_runtime` | Runtime de containers do Debian, só com um usuário técnico declarado |
| `backup_client` | Contrato inicial do cliente de backup |
| `monitoring_agent` | Contrato inicial de monitoramento |
| `github_actions_runner` | Runner do GitHub Actions em versão exata e checksum verificado |
| `cloudinit_guest` | Configuração pós-clone de guests Linux |
| `cloudflare_access_application` | Aplicações Cloudflare Access com escopo de path |
| `proxmox_backup_storage` | Mount persistente e storage `dir` de backups no Proxmox |
| `proxmox_change_guard` | Guarda compartilhada para mudanças de rede no Proxmox (só via `tasks_from`) |
| `proxmox_firewall` | Firewall do datacenter, dos nós e dos guests declarados |
| `proxmox_guest_network` | Move um guest LXC entre bridges, com rollback |
| `proxmox_guest_nic` | Hot-plug de uma NIC secundária num guest LXC em execução |
| `proxmox_guest_routes` | Rota própria de um guest da LAN para as VNets |
| `proxmox_lxc_guest` | Clone completo de um LXC a partir de um template aprovado |
| `proxmox_node_routes` | Rota das VNets em cada nó Proxmox pelo roteador da zona |
| `proxmox_readonly` | Validação somente leitura para consumidores de templates |
| `proxmox_router_vm` | VM roteadora da isolação de rede, clonada de um template aprovado |
| `proxmox_sdn` | Zonas SDN VXLAN e VNets declaradas no inventário privado |
| `network_router` | Guest roteador das VNets: forwarding, nftables por zona e dnsmasq |

Cada role tem o próprio `README.md` com variáveis, pré-requisitos e execução.

## Contratos entre roles e com o consumidor

- `proxmox_sdn` usa `proxmox_change_guard` por `include_role` com nome curto. Um
  role dentro de uma collection procura primeiro a própria collection. Roles de
  fora (por exemplo `samba_ad_router_nic`) devem usar o FQCN
  `viniclus.infra_core.proxmox_change_guard`.
- `proxmox_guest_nic` lê `files/guest-mtu.sh` de `proxmox_guest_network` pelo
  caminho do role irmão. Os dois são publicados juntos.
- Variáveis compartilhadas sem prefixo, mantidas por compatibilidade com o
  inventário privado:
  - `pve_host`, `pve_token_id` e `pve_token_secret` (`proxmox_lxc_guest`);
  - `cloudflare_api_token` (`cloudflare_access_application`).
- O role `deploy_runner_ssh_access`, que fica no infra-ansible, lê
  `proxmox_lxc_guest_node` e `proxmox_lxc_guest_vmid` do escopo da play. Esses
  nomes fazem parte do contrato público de `proxmox_lxc_guest`.

## Desenvolvimento

```bash
python -m pip install --require-hashes --only-binary=:all: -r tools/ci/requirements-ci.txt
ansible-galaxy collection install -r tools/ci/requirements.yml -p .ansible/collections
export ANSIBLE_COLLECTIONS_PATH=$PWD/.ansible/collections CI_LOCK_COLLECTIONS_PATH=$PWD/.ansible/collections
yamllint .
ansible-lint .
python -m pytest -q -n 4
pwsh -NoProfile -File tests/Validate-ProxmoxBackupStorageRole.ps1
pwsh -NoProfile -File tests/Validate-GitHubRunnerMatrix.ps1
```

Os testes executam os roles por nome curto (`ansible.cfg` com
`roles_path = roles`). `tests/test_collection_install.py` instala a collection a
partir de uma tag git num diretório temporário e prova o consumo por FQCN.

## Release

1. Num PR, atualize `version` no `galaxy.yml` e adicione a seção `## X.Y.Z` no
   `CHANGELOG.md`.
2. Depois do merge, crie e envie a tag `X.Y.Z` no commit do `main`.
3. O workflow `release` roda a validação completa, confere tag, `galaxy.yml` e
   `CHANGELOG.md`, gera o tarball e publica o release com o sha256.
4. Em cada consumidor, abra um PR que muda só o `version` no `requirements.yml`.

Tags são imutáveis: um ruleset do repositório bloqueia atualização e remoção.
Uma correção vira uma versão nova, nunca uma tag movida.
