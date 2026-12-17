# macOS Nix configuration

Both Apple Silicon Macs use Determinate Nix, nix-darwin, Home Manager, and nvf. The host registry is in `lib/hosts.nix`. Both accounts are named `nunocf`; always select the host explicitly.

Where things live:

- `darwin/` and `home/`: shared by every Mac. Feature switches (`my.homebrew.enable`, `my.raycast.enable`) are in `darwin/features.nix`.
- `hosts/<name>/`: only what differs per machine (casks, SSH hosts, git includes, trusted users).
- `lib/identities.nix`: names, emails, and SSH keys. `lib/theme.nix`: the Everforest palette used by kitty, nvf, fzf, and lazygit.

| Host                         | Ownership                                                                                                                                                                                 |
| ---------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `my-macbook`                 | Personal system preferences, Homebrew GUI apps, Raycast, and personal SSH. Homebrew cleanup and automatic upgrades are disabled. The Codex desktop app is managed separately.             |
| `nuno-rivero-macbook` (work) | User tools, kitty, GitLab, and the editor. No Homebrew, default-browser activation, Dock management, or personal SSH host. IT retains its hostname, login policy, and GUI app management. |

## Build before switching

Clone the intended revision to `~/.config/nix`. For a fresh machine, first install Command Line Tools and Determinate Nix; on a managed Mac confirm IT approval. From the checkout:

```sh
nix flake check
nix build .#darwinConfigurations.nuno-rivero-macbook.system
```

Use `my-macbook` instead on personal. Building does not activate the result. Record the existing generation and review conflicts before proceeding. Never move managed startup files aside automatically. Only on the matching laptop, after review:

```sh
sudo ./result/sw/bin/darwin-rebuild switch --flake "$PWD#nuno-rivero-macbook"
```

Use the corresponding explicit target on personal. After bootstrap, `nix-switch` runs `nh darwin switch` for this host: it shows the package diff and asks before activating, and uses plain Nix output (`--no-nom`), because nix-output-monitor cannot yet parse Determinate Nix 3's log messages; run `nix-check` (the full `nix flake check`, including lint and both hosts) before committing. `nix fmt` formats the repo. Keep the previous generation during rollout. Nix rollback does not revert third-party installations or arbitrary changes to user data.

## Rivero first login

- Clone this repository to `~/.config/nix` before running the Rivero cache onboarding script: the script creates files in that same directory. Run the original, unredacted script only on the work Mac. Keep it outside the repository; it contains a personal token. Never add `nix.conf` or `netrc` to Git or Nix-managed files. The root `.gitignore` protects those generated files from accidental staging, not from force-adding or exposing an already tracked file.
- The Rivero cache is separate from this configuration and may need daemon-side trust and credentials. A successful cache reachability test alone does not prove that daemon builds use it. If project builds miss the cache, ask Rivero infrastructure for its approved Determinate Nix setup; do not grant `trusted-users` access or copy credentials into the Nix store without their guidance. Renew the token before it expires.
- Leave Dia and Spotlight as configured. Open kitty once and use **Options > Keep in Dock**. Check Managed Software Center for BetterDisplay before using an IT-approved standalone installer.
- Confirm the company GitLab domain. Generate a dedicated key at `~/.ssh/id_ed25519_rivero` and register only its public key with GitLab. GitHub uses a separate key. Run `glab auth login` for the company host from a Rivero devenv shell, which provides `glab` (it is not installed on the host).
- The default commit email is the work address. Personal projects belong under `~/src/personal/`; that directory and the config checkout at `~/.config/nix` use the personal email. Verify with `git var GIT_AUTHOR_IDENT`. Adding a personal remote never changes the author.
- No Codex CLI, adapter, or personal Keychain API lookup is required on either machine.

## Editor and project tools

Home Manager copies macOS apps into `~/Applications/Home Manager Apps` for Spotlight. Updating copied apps can require App Management permission for the terminal running the switch; grant it only if permitted by your organization's policy.

Shared editor modules are under `home/nvim/`. Both hosts install `devenv` and direnv; follow each project's own setup and trust instructions for entering its environment.
Rust uses rustup on both Macs. Install a toolchain once with `rustup default stable`, then run `rustup component add rust-analyzer rustfmt`. Projects can override the toolchain. Neovim resolves rust-analyzer from the active environment, so project shells can supply their own.

## Nix daemon settings

`determinateNix.customSettings` writes `/etc/nix/nix.custom.conf` (shared: the devenv binary cache). The work Mac keeps `trusted-users = root nunocf` as the installer set it, because the Rivero cache in `~/.config/nix/nix.conf` is only honoured for trusted users. If activation stops on an unexpected `/etc/nix/nix.custom.conf`, review it and move it to `nix.custom.conf.before-nix-darwin`.

## Commit signing

Commits are signed with SSH using the identity's key (`~/.ssh/id_ed25519.pub` personal, `~/.ssh/id_ed25519_rivero.pub` work). Add each public key as a **signing key** on GitHub or GitLab for commits to show as verified.
