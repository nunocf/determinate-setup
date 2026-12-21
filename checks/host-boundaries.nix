{
  pkgs,
  darwinConfigurations,
}: let
  ids = import ../lib/identities.nix;
  p = darwinConfigurations.my-macbook.config;
  r = darwinConfigurations.nuno-rivero-macbook.config;
  personal = p.home-manager.users.nunocf;
  work = r.home-manager.users.nunocf;
  sshConfig = hm: hm.home.file.".ssh/config".source;
in
  assert p.homebrew.enable && !r.homebrew.enable;
  assert p.homebrew.onActivation.cleanup == "none";
  assert p.my.raycast.enable && !r.my.raycast.enable;
  assert !r.nix-homebrew.enable;
  assert r.security.pam.services.sudo_local.touchIdAuth;
  assert r.networking.hostName == null;
  assert r.determinateNix.customSettings.trusted-users == ["root" "nunocf"];
  assert p.determinateNix.customSettings.trusted-users == [];
  assert work.launchd.agents.day-brief.enable && work.launchd.agents.day-wrap.enable;
  assert !(personal.launchd.agents ? day-brief) && !(personal.launchd.agents ? day-wrap);
  assert !(work.home.activation ? setDefaultBrowser);
  assert !(personal.home.activation ? setDefaultBrowser);
  assert personal.targets.darwin.copyApps.enable && !personal.targets.darwin.linkApps.enable;
  assert work.targets.darwin.copyApps.enable && !work.targets.darwin.linkApps.enable;
  assert personal.programs.nvf.settings.vim.languages.rust.lsp.package == ["rust-analyzer"];
  assert work.programs.nvf.settings.vim.languages.rust.treesitter.enable;
    pkgs.runCommand "host-boundaries" {nativeBuildInputs = [pkgs.git];} ''
      set -eu
      export HOME="$PWD/home" GIT_CONFIG_NOSYSTEM=1
      mkdir -p "$HOME/src/personal"
      personal=${personal.home.path}
      work=${work.home.path}
      for profile in "$personal" "$work"; do
        test ! -e "$profile/bin/codex"
        test ! -e "$profile/bin/codex-acp"
        test ! -e "$profile/bin/tmux"
        # glab comes from the Rivero devenv shells (riveropkgs users/nunocf), not the host.
        test ! -e "$profile/bin/glab"
        test -x "$profile/bin/rustup"
        test -x "$profile/bin/cabal-fmt"
        test -x "$profile/bin/devenv"
        test -x "$profile/bin/nh"
      done

      grep -Fq "Host wine-store-prod" ${sshConfig personal}
      grep -Fq "Host gitlab.com" ${sshConfig work}
      for cfg in ${sshConfig personal} ${sshConfig work}; do
        grep -A3 "^Host github.com" "$cfg" | grep -Fxq "  IdentityFile ${ids.personal.sshKey}"
        # The wildcard must come last or it would shadow the specific hosts.
        test "$(grep '^Host ' "$cfg" | tail -n1)" = "Host *"
      done
      if grep -Eq "wine-store-prod|100[.]65[.]38[.]84" ${sshConfig work} ||
         grep -Fq "gitlab.com" ${sshConfig personal}; then exit 1; fi

      export GIT_CONFIG_GLOBAL=${work.xdg.configFile."git/config".source}
      git init -q "$HOME/work"
      git -C "$HOME/work" remote add origin git@gitlab.com:company/project.git
      git -C "$HOME/work" remote add fork git@github.com:nunocf/project.git
      git -C "$HOME/work" var GIT_AUTHOR_IDENT | grep -Fq '<${ids.work.email}>'
      test "$(git -C "$HOME/work" config user.signingkey)" = "${ids.work.sshKey}.pub"
      for dir in "$HOME/src/personal/project" "$HOME/.config/nix"; do
        git init -q "$dir"
        git -C "$dir" var GIT_AUTHOR_IDENT | grep -Fq '<${ids.personal.email}>'
        test "$(git -C "$dir" config user.signingkey)" = "${ids.personal.sshKey}.pub"
      done
      export GIT_CONFIG_GLOBAL=${personal.xdg.configFile."git/config".source}
      git -C "$HOME/work" var GIT_AUTHOR_IDENT | grep -Fq '<${ids.personal.email}>'

      for profile in "$personal" "$work"; do
        "$profile/bin/nvim" --headless -i NONE \
          -c 'lua local ok, err = pcall(dofile, "${./fixtures/editor-smoke.lua}"); if not ok then print(err); vim.cmd("cquit 1") end' \
          -c 'qall!'
      done
      touch "$out"
    ''
