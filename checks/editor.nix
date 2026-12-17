# Starts the configured Neovim headless and checks that what the config sets up
# works with the packaged tools: no startup errors or deprecations, every
# language gets its filetype, parser, language server and formatters, every
# linter reports on a file with a known problem, and snacks modules are on or
# off as configured. One check per host.
{
  pkgs,
  name,
  hm,
}: let
  inherit (pkgs) lib;
  vimCfg = hm.programs.nvf.settings.vim;

  # One sample per language nvf enables; `lsp` is the client that must attach
  # (null: none expected in a plain shell).
  languages = {
    nix = {
      file = "a.nix";
      text = "{ a = 1; }\n";
      lsp = "nil";
    };
    lua = {
      file = "a.lua";
      text = "local x = 1\nprint(x)\n";
      lsp = "lua-language-server";
    };
    html = {
      file = "a.html";
      text = "<!doctype html>\n<html><body><p>hi</p></body></html>\n";
      lsp = "superhtml";
    };
    css = {
      file = "a.css";
      text = "body { color: red; }\n";
      lsp = "vscode-css-language-server";
    };
    bash = {
      file = "a.sh";
      text = "#!/bin/sh\necho hi\n";
      lsp = "bash-language-server";
    };
    ts = {
      file = "a.ts";
      text = "const x: number = 1;\nconsole.log(x);\n";
      lsp = "typescript-language-server";
    };
    markdown = {
      file = "a.md";
      text = "# Title\n\nText.\n";
      lsp = "marksman";
    };
    rust = {
      file = "rs/src/main.rs";
      text = "fn main() {}\n";
      lsp = "rust-analyzer";
    };
    # HLS comes from the project's dev shell; outside one the config says so.
    haskell = {
      file = "Main.hs";
      text = "module Main where\n\nmain :: IO ()\nmain = pure ()\n";
      lsp = null;
    };
  };

  # A file each linter must report at least one problem in.
  linterSamples = {
    shellcheck = {
      file = "lint/bad.sh";
      text = "#!/bin/sh\necho $1\n";
    };
    luacheck = {
      file = "lint/bad.lua";
      text = "local unused = 1\n";
    };
    statix = {
      file = "lint/bad.nix";
      text = "{ a = let in 1; }\n";
    };
    markdownlint-cli2 = {
      file = "lint/bad.md";
      text = "# T\n\n\n\nText.\n";
    };
    stylelint = {
      file = "web/bad.css";
      text = "a { colr: red; }\n";
    };
    eslint_d = {
      file = "web/bad.js";
      text = "const unused = 1;\n";
    };
  };

  # nvf reports TypeScript as both `ts` and its alias `typescript`.
  enabledLanguages = lib.remove "typescript" (lib.attrNames (lib.filterAttrs (_: l: l.enable or false) vimCfg.languages));
  usedLinters = lib.unique (lib.flatten (lib.attrValues vimCfg.diagnostics.nvim-lint.linters_by_ft));
  missing = what: have: want: let
    m = lib.subtractLists have want;
  in
    lib.assertMsg (m == []) "checks/editor.nix: add a sample for ${what} ${lib.concatStringsSep ", " m}";

  snacksOpts = vimCfg.utility.snacks-nvim.setupOpts;
  snacksModules = lib.filterAttrs (_: v: lib.isAttrs v) snacksOpts;
  wrongKeys = lib.attrNames (lib.filterAttrs (_: v: v ? enable) snacksModules);

  spec = {
    inherit languages;
    linters = lib.mapAttrs (_: s: s.file) (lib.getAttrs usedLinters linterSamples);
    snacks = lib.mapAttrs (_: v: v.enabled) (lib.filterAttrs (_: v: v ? enabled) snacksModules);
    allowed_notifications = ["Haskell LSP is off: no haskell-language-server-wrapper on PATH."];
  };

  writeSample = s: ''
    mkdir -p "$(dirname ${lib.escapeShellArg s.file})"
    printf '%s' ${lib.escapeShellArg s.text} > ${lib.escapeShellArg s.file}
  '';
in
  assert missing "languages" (lib.attrNames languages) enabledLanguages;
  assert missing "linters" (lib.attrNames linterSamples) usedLinters;
  assert lib.assertMsg (wrongKeys == [])
  "snacks reads `enabled`, not `enable`: fix ${lib.concatStringsSep ", " wrongKeys} in home/nvim/snacks-nvim.nix";
    pkgs.runCommand "${name}-editor" {
      __darwinAllowLocalNetworking = true; # eslint_d talks to its daemon on localhost
    } ''
      set -euo pipefail
      export HOME="$PWD/home" XDG_STATE_HOME="$PWD/state" XDG_CACHE_HOME="$PWD/cache"
      mkdir -p "$HOME" proj && cd proj

      ${lib.concatMapStrings writeSample (lib.attrValues languages ++ lib.attrValues linterSamples)}
      printf '[package]\nname = "a"\nversion = "0.1.0"\nedition = "2021"\n' > rs/Cargo.toml
      echo '{"rules":{"property-no-unknown":true}}' > web/.stylelintrc.json
      echo '{"type":"module"}' > web/package.json
      echo 'export default [{ rules: { "no-unused-vars": "error" } }];' > web/eslint.config.js
      # eslint_d keeps its daemon state next to the project's eslint, so the
      # project needs its own copy, as real JS projects have.
      cp -R ${pkgs.eslint_d}/lib/node_modules/eslint_d/node_modules web/node_modules
      chmod -R u+w web/node_modules

      # The home profile, with a Rust toolchain ahead of it as a project dev
      # shell puts one (rustup's proxies have no toolchain here).
      # eslint_d's first, cold start outlasts its own wait ("Timed out waiting
      # for config") though the daemon comes up: start it and wait for it here.
      (
        cd web
        ${pkgs.eslint_d}/bin/eslint_d start >/dev/null 2>&1 || true
        for _ in $(seq 60); do
          ${pkgs.eslint_d}/bin/eslint_d status | grep -q Running && exit 0
          sleep 1
        done
        echo "eslint_d did not start" >&2; exit 1
      )

      export PATH="${lib.makeBinPath (with pkgs; [cargo rustc rust-analyzer rustfmt clippy])}:${hm.home.path}/bin:$PATH"
      CHECK_SPEC=${pkgs.writeText "editor-spec.json" (builtins.toJSON spec)} \
      CHECK_OUT="$PWD/../result.txt" \
        timeout 300 nvim --headless -i NONE --cmd "luafile ${./fixtures/editor-check.lua}" || true
      ${pkgs.eslint_d}/bin/eslint_d stop >/dev/null 2>&1 || true

      cat ../result.txt
      grep -qx "PASS" ../result.txt
      touch "$out"
    ''
