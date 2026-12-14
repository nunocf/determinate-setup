# macOS Nix configuration

Both Apple Silicon Macs use Determinate Nix, nix-darwin, Home Manager, and nvf. The host registry is in `lib/hosts.nix`. Both accounts are named `nunocf`; always select the host explicitly.

| Host             | Ownership                                                                                                                                                                                 |
| ---------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `my-macbook`     | Personal system preferences, Homebrew GUI apps, personal SSH, and devenv. Homebrew cleanup and automatic upgrades are disabled. The Codex desktop app is managed separately.              |
| `rivero-macbook` | User tools, kitty, GitLab, and the editor. No Homebrew, default-browser activation, Dock management, or personal SSH host. IT retains its hostname, login policy, and GUI app management. |

## Build before switching

Clone the intended revision to `~/.config/nix`. For a fresh machine, first install Command Line Tools and Determinate Nix; on a managed Mac confirm IT approval. From the checkout:

```sh
nix flake check
nix build .#darwinConfigurations.rivero-macbook.system
```

Use `my-macbook` instead on personal. Building does not activate the result. Record the existing generation and review conflicts before proceeding. Never move managed startup files aside automatically. Only on the matching laptop, after review:

```sh
sudo ./result/sw/bin/darwin-rebuild switch --flake "$PWD#rivero-macbook"
```

Use the corresponding explicit target on personal. After bootstrap, `nix-switch` checks the flake and switches the configured host. Keep the previous generation during rollout. Nix rollback does not revert third-party installations or arbitrary changes to user data.

## Rivero first login

- Clone this repository to `~/.config/nix` before running the Rivero cache onboarding script: the script creates files in that same directory. Run the original, unredacted script only on the work Mac. Keep it outside the repository; it contains a personal token. Never add `nix.conf` or `netrc` to Git or Nix-managed files. The root `.gitignore` protects those generated files from accidental staging, not from force-adding or exposing an already tracked file.
- The Rivero cache is separate from this configuration and may need daemon-side trust and credentials. A successful cache reachability test alone does not prove that daemon builds use it. If project builds miss the cache, ask Rivero infrastructure for its approved Determinate Nix setup; do not grant `trusted-users` access or copy credentials into the Nix store without their guidance. Renew the token before it expires.
- Leave Dia and Spotlight as configured. Open kitty once and use **Options > Keep in Dock**. Check Managed Software Center for BetterDisplay before using an IT-approved standalone installer.
- Confirm the company GitLab domain. Generate a dedicated key at `~/.ssh/id_ed25519_rivero` and register only its public key with GitLab. GitHub uses a separate key. Run `glab auth login` for the company host.
- The default commit email is the work address. Personal projects belong under `~/src/personal/`; that directory and the config checkout at `~/.config/nix` use the personal email. Verify with `git var GIT_AUTHOR_IDENT`. Adding a personal remote never changes the author.
- Install the approved native Claude CLI separately for the work-only editor terminal shortcut. No Codex CLI, adapter, or personal Keychain API lookup is required on either machine.

## Editor and project tools

Home Manager copies macOS apps into `~/Applications/Home Manager Apps` for Spotlight. Updating copied apps can require App Management permission for the terminal running the switch; grant it only if permitted by your organization's policy.

Shared editor modules are under `home/nvim/`. Both hosts install `devenv` and direnv; follow each project's own setup and trust instructions for entering its environment. The standalone Home Manager builder remains available for future hosts; neither current laptop uses it.

Rust uses rustup on both Macs. Install a toolchain once with `rustup default stable`, then run `rustup component add rust-analyzer rustfmt`. Projects can override the toolchain. Neovim resolves rust-analyzer from the active environment, so project shells can supply their own.
