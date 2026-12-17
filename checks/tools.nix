# Runs each configured CLI tool against the config home-manager generates for
# it, so a tool update that renames or drops a setting fails `nix flake check`
# instead of breaking at runtime. One check per host.
{
  pkgs,
  name,
  hm,
}: let
  files = hm.home-files;
  inherit (hm.programs) lazygit kitty starship nh fzf bat git zsh;
  delta = hm.programs.delta.package;
  # nh's flags as the nix-switch alias uses them.
  nhFlags = builtins.filter (pkgs.lib.hasPrefix "--") (pkgs.lib.splitString " " hm.programs.zsh.shellAliases.nix-switch);
in
  pkgs.runCommand "${name}-tools" {
    nativeBuildInputs = [pkgs.check-jsonschema pkgs.gnugrep];
  } ''
    set -euo pipefail
    export HOME="$PWD/home"
    mkdir -p "$HOME"
    fail() { echo "FAIL: $*" >&2; exit 1; }

    # C1 lazygit: the generated config is valid for the packaged version's own
    # schema. Renamed or dropped keys fail here, not as an exit on startup.
    check-jsonschema --schemafile ${lazygit.package.src}/schema/config.json \
      "${files}/Library/Application Support/lazygit/config.yml"

    # C6 ssh: the generated config parses with a non-Apple ssh for every host
    # (Apple-only options must be in IgnoreUnknown).
    for host in $(grep '^Host ' ${files}/.ssh/config | cut -d' ' -f2); do
      ${pkgs.openssh}/bin/ssh -T -F ${files}/.ssh/config -G "''${host/\*/any.example}" >/dev/null \
        || fail "ssh rejects the config for $host"
    done

    # C7 kitty: no unknown or invalid keys in kitty.conf.
    msg=$(${kitty.package}/bin/kitty +runpy \
      'import sys; from kitty.config import load_config; load_config(sys.argv[-1])' \
      ${files}/.config/kitty/kitty.conf 2>&1)
    if [ -n "$msg" ]; then fail "kitty: $msg"; fi

    # C8 shell: .zshrc parses, and starship knows every key in its config.
    ${zsh.package}/bin/zsh -n ${files}/.zshrc || fail "zsh: .zshrc does not parse"
    msg=$(STARSHIP_CONFIG=${files}/.config/starship.toml STARSHIP_LOG=warn \
      ${starship.package}/bin/starship prompt 2>&1 >/dev/null)
    if [ -n "$msg" ]; then fail "starship: $msg"; fi

    # C9 git, delta, fzf, bat run with their generated config and options.
    export GIT_CONFIG_GLOBAL=${files}/.config/git/config GIT_CONFIG_NOSYSTEM=1
    ${git.package}/bin/git config --list >/dev/null || fail "git config does not parse"
    printf 'a\nb\n' > a; printf 'a\nc\n' > b
    diff=$(${git.package}/bin/git diff --no-index a b || true)
    for args in "" ${pkgs.lib.escapeShellArgs (map (r: pkgs.lib.removePrefix "delta " r.command) lazygit.settings.git.diffRenderers)}; do
      msg=$(printf '%s\n' "$diff" | ${delta}/bin/delta $args 2>&1 >/dev/null) || fail "delta $args: $msg"
      if [ -n "$msg" ]; then fail "delta $args: $msg"; fi
    done
    rc=0
    FZF_DEFAULT_OPTS=${pkgs.lib.escapeShellArg hm.home.sessionVariables.FZF_DEFAULT_OPTS} \
      ${fzf.package}/bin/fzf --filter x </dev/null >/dev/null 2>err || rc=$?
    # 1 = no match (fine); 2 = bad option or colour.
    [ "$rc" -le 1 ] || fail "fzf: $(cat err)"
    BAT_CONFIG_PATH=${files}/.config/bat/config ${bat.package}/bin/bat --color=always a >/dev/null 2>err \
      || fail "bat: $(cat err)"
    if [ -s err ]; then fail "bat: $(cat err)"; fi

    # C10 nh: every flag nix-switch passes still exists.
    help=$(${nh.package}/bin/nh darwin switch --help)
    for flag in ${pkgs.lib.escapeShellArgs nhFlags}; do
      grep -qe "$flag\b" <<<"$help" || fail "nh darwin switch has no $flag"
    done

    touch "$out"
  ''
