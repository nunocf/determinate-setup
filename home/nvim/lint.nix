{
  pkgs,
  lib,
  ...
}: let
  optionalLinter = condition: name: lib.optional condition name;
  # Runs the project's own linter when it is on PATH (a dev shell), else the
  # pinned one. Only `cmd` is replaced, so nvim-lint keeps its own arguments
  # and output parser for each linter.
  preferPath = package: binary:
    toString (pkgs.writeShellScript "${binary}-prefer-path" ''
      if command -v ${binary} >/dev/null 2>&1; then exec ${binary} "$@"; fi
      exec ${lib.getExe' package binary} "$@"
    '');
  statixEnabled = pkgs ? statix;
  shellcheckEnabled = pkgs ? shellcheck;
  luacheckEnabled = pkgs.luajitPackages ? luacheck;
  markdownlintEnabled = pkgs ? markdownlint-cli2;
  eslintEnabled = pkgs ? eslint_d;
  stylelintEnabled = pkgs ? stylelint;
in {
  enable = true;
  lint_after_save = true;

  # nvf's default looks for `required_files` only in nvim's working directory,
  # so a linter whose config sits in a subproject (frontend/eslint.config.js,
  # with nvim at the repo root) never ran. Here the config is searched upward
  # from the file, and the linter runs in that directory, where eslint_d also
  # finds the project's eslint.
  lint_function = lib.generators.mkLuaInline ''
    function(buf)
      local lint = require("lint")
      local ft = vim.api.nvim_get_option_value("filetype", { buf = buf })
      local file = vim.api.nvim_buf_get_name(buf)
      for _, name in ipairs(lint.linters_by_ft[ft] or {}) do
        local linter = lint.linters[name]
        assert(linter, "Linter with name `" .. name .. "` not available")
        if type(linter) == "function" then
          linter = linter()
        end
        linter.name = linter.name or name
        if linter.required_files == nil then
          lint.lint(linter)
        else
          local config = vim.fs.find(linter.required_files, {
            upward = true,
            path = vim.fs.dirname(file),
            stop = vim.uv.os_homedir(),
          })[1]
          if config then
            lint.lint(linter, { cwd = vim.fs.dirname(config) })
          end
        end
      end
    end
  '';

  linters_by_ft = {
    nix = optionalLinter statixEnabled "statix";
    sh = optionalLinter shellcheckEnabled "shellcheck";
    bash = optionalLinter shellcheckEnabled "shellcheck";
    lua = optionalLinter luacheckEnabled "luacheck";
    javascript = optionalLinter eslintEnabled "eslint_d";
    javascriptreact = optionalLinter eslintEnabled "eslint_d";
    typescript = optionalLinter eslintEnabled "eslint_d";
    typescriptreact = optionalLinter eslintEnabled "eslint_d";
    css = optionalLinter stylelintEnabled "stylelint";
    scss = optionalLinter stylelintEnabled "stylelint";
    markdown = optionalLinter markdownlintEnabled "markdownlint-cli2";
  };

  linters = {
    shellcheck.cmd = preferPath pkgs.shellcheck "shellcheck";
    luacheck.cmd = preferPath pkgs.luajitPackages.luacheck "luacheck";
    markdownlint-cli2.cmd = preferPath pkgs.markdownlint-cli2 "markdownlint-cli2";

    eslint_d = {
      cmd = preferPath pkgs.eslint_d "eslint_d";
      required_files = [
        "eslint.config.js"
        "eslint.config.mjs"
        "eslint.config.cjs"
        ".eslintrc"
        ".eslintrc.js"
        ".eslintrc.cjs"
        ".eslintrc.json"
        ".eslintrc.yaml"
        ".eslintrc.yml"
      ];
    };

    stylelint = {
      cmd = preferPath pkgs.stylelint "stylelint";
      required_files = [
        "stylelint.config.js"
        "stylelint.config.cjs"
        "stylelint.config.mjs"
        ".stylelintrc"
        ".stylelintrc.js"
        ".stylelintrc.cjs"
        ".stylelintrc.json"
        ".stylelintrc.yaml"
        ".stylelintrc.yml"
        "package.json"
      ];
    };
  };
}
