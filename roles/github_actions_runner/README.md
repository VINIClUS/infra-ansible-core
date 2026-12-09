# github_actions_runner

Installs an exact, checksum-verified GitHub Actions runner release on a Debian
or Ubuntu systemd host. The role supports x86_64 and aarch64 LXC guests and VMs,
uses a dedicated system account, and installs the service through the runner's
generated `svc.sh` helper.

The consumer owns the runner's identity. `github_actions_runner_repository_url`
has no default: set it to the `https://github.com/<owner>/<repo>` (or
`https://github.com/<owner>`) URL the runner registers with. The role fails
before changing the host when it is missing or malformed. The runner is named
after the inventory host (`github_actions_runner_name`) and carries the generic
labels `linux` and its effective runner architecture (`x64` or `arm64`). A
consumer whose workflows select the runner by an extra label sets
`github_actions_runner_labels` itself, for example:

```yaml
github_actions_runner_repository_url: https://github.com/example-org/example-repo
github_actions_runner_labels:
  - deploy
  - linux
  - "{{ github_actions_runner_architecture }}"
```

Initial bootstrap requires `GITHUB_ACTIONS_RUNNER_REGISTRATION_TOKEN` in the
Ansible controller environment. The role reads it only while `.runner` is
absent, marks both validation and registration as `no_log`, and never persists
the token in Ansible-managed files. Subsequent runs do not require the token.

Runner files are extracted into a versioned release directory and activated at
`/opt/github-actions-runner`. The generated systemd unit is enabled and started.
The official runner's built-in self-update remains enabled; the role reports
only its effective version, name, labels, and service state.

The role does not add sudoers entries. Workflows needing privileged operations
must receive narrowly scoped authorization separately.
