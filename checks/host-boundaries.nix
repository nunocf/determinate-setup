{
  pkgs,
  darwinConfigurations,
}: let
  p = darwinConfigurations.my-macbook.config;
  r = darwinConfigurations.rivero-macbook.config;
  personal = p.home-manager.users.nunocf;
  work = r.home-manager.users.nunocf;
in
  assert p.homebrew.enable && !r.homebrew.enable;
  assert p.homebrew.onActivation.cleanup == "none";
  assert !(r ? nix-homebrew);
  assert !r.security.pam.services.sudo_local.touchIdAuth;
  assert r.networking.hostName == null;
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
        test -x "$profile/bin/rustup"
        test -x "$profile/bin/cabal-fmt"
        done
        test -x "$personal/bin/devenv"
      test -x "$work/bin/devenv"
        test -x "$work/bin/glab"
        test ! -e "$personal/bin/glab"
        grep -Fq "Host wine-store-prod" ${personal.home.file.".ssh/config".source}
        grep -Fq "Host gitlab.com" ${work.home.file.".ssh/config".source}
        if grep -Eq "wine-store-prod|100[.]65[.]38[.]84" ${work.home.file.".ssh/config".source} ||
           grep -Fq "gitlab.com" ${personal.home.file.".ssh/config".source}; then exit 1; fi

        export GIT_CONFIG_GLOBAL=${work.xdg.configFile."git/config".source}
        git init -q "$HOME/work"
        git -C "$HOME/work" remote add origin git@gitlab.com:company/project.git
        git -C "$HOME/work" remote add fork git@github.com:nunocf/project.git
        git -C "$HOME/work" var GIT_AUTHOR_IDENT | grep -Fq '<nuno@rivero.tech>'
        for dir in "$HOME/src/personal/project" "$HOME/.config/nix"; do
          git init -q "$dir"
          git -C "$dir" var GIT_AUTHOR_IDENT | grep -Fq '<nunogcferreira@gmail.com>'
        done
        export GIT_CONFIG_GLOBAL=${personal.xdg.configFile."git/config".source}
        git -C "$HOME/work" var GIT_AUTHOR_IDENT | grep -Fq '<nunogcferreira@gmail.com>'

        for profile in "$personal" "$work"; do
          export EXPECT_CLAUDE=0
          if [ "$profile" = "$work" ]; then export EXPECT_CLAUDE=1; fi
          "$profile/bin/nvim" --headless -i NONE \
            -c 'lua local ok, err = pcall(dofile, "${./fixtures/editor-smoke.lua}"); if not ok then print(err); vim.cmd("cquit 1") end' \
            -c 'qall!'
        done
        touch "$out"
    ''
