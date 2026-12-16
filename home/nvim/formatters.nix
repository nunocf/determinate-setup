{
  pkgs,
  lib,
  ...
}: let
  mkLuaInline = lib.generators.mkLuaInline;

  # Run the project's own formatter when the shell (devenv/direnv) provides
  # one, otherwise the pinned Nix build. `args` follow the binary; conform's
  # positional arguments arrive as "$@".
  shellFirst = {
    binary,
    package,
    args ? ''"$@"'',
    extra ? [],
  }: {
    command = "sh";
    args =
      [
        "-c"
        ''
          if command -v ${binary} >/dev/null 2>&1; then
            exec ${binary} ${args}
          else
            exec ${lib.getExe' package binary} ${args}
          fi
        ''
        "sh"
      ]
      ++ extra;
    stdin = true;
  };
  prettierd = ["prettierd"];
in {
  enable = true;
  setupOpts = {
    format_on_save = {
      timeout_ms = 2000;
      lsp_format = "never";
      quiet = false;
      format_after_save = false;
      condition = ''
        function(_, bufnr)
          return not vim.g.disable_autoformat and not vim.b[bufnr].disable_autoformat
        end
      '';
    };

    formatters_by_ft = {
      nix = ["alejandra"];
      haskell = ["fourmolu"];
      rust = ["rustfmt"];
      cabal = ["cabal_fmt"];
      lua = ["stylua"];
      sql = ["pg_format"];
      ruby = ["rubocop"];
      sh = ["shfmt"];
      bash = ["shfmt"];
      javascript = prettierd;
      javascriptreact = prettierd;
      typescript = prettierd;
      typescriptreact = prettierd;
      tsx = prettierd;
      html = prettierd;
      css = prettierd;
      scss = prettierd;
      json = prettierd;
      jsonc = prettierd;
      yaml = prettierd;
      markdown = prettierd;
    };

    formatters = {
      stylua_injected = {
        format = mkLuaInline ''
          function(self, ctx, lines, callback)
            local stylua = "${lib.getExe pkgs.stylua}"

            local function split_lines(text)
              text = text:gsub("\r", "")
              return vim.split(text, "\n", { plain = true })
            end

            local function run_stylua(input)
              local result = vim.system(
                { stylua, "--stdin-filepath", ctx.filename, "-" },
                { stdin = input, text = true }
              ):wait()

              if result.code == 0 then
                return split_lines(result.stdout or "")
              end

              return nil, result.stderr or "stylua failed"
            end

            local text = table.concat(lines, "\n")
            local formatted, err = run_stylua(text)
            if formatted then
              callback(nil, formatted)
              return
            end

            local wrapped = "return " .. text:gsub("^%s*\n+", "")
            formatted, err = run_stylua(wrapped)
            if formatted then
              if formatted[1] then
                formatted[1] = formatted[1]:gsub("^return%s+", "", 1)
              end
              callback(nil, formatted)
              return
            end

            callback(nil, lines)
          end
        '';
      };
      alejandra = shellFirst {
        binary = "alejandra";
        package = pkgs.alejandra;
        extra = ["--"];
      };
      stylua = shellFirst {
        binary = "stylua";
        package = pkgs.stylua;
        extra = ["--stdin-filepath" "$FILENAME" "-"];
      };
      injected = {
        options = {
          ignore_errors = true;
          lang_to_formatters = {
            lua = ["stylua_injected"];
            sql = ["pg_format"];
          };
        };
      };
      shfmt = shellFirst {
        binary = "shfmt";
        package = pkgs.shfmt;
      };
      prettierd = shellFirst {
        binary = "prettierd";
        package = pkgs.prettierd;
        extra = ["$FILENAME"];
      };
      fourmolu =
        shellFirst {
          binary = "fourmolu";
          package = pkgs.fourmolu;
          args = ''--ghc-opt=-XImportQualifiedPost --stdin-input-file "$FILENAME"'';
          extra = ["--"];
        }
        // {cwd = null;};
      rubocop = shellFirst {
        binary = "rubocop";
        package = pkgs.rubocop;
        args = ''-A --stdin "$1"'';
        extra = ["$FILENAME"];
      };
      cabal_fmt = {
        command = "cabal-fmt";
        args = ["--inplace" "$FILENAME"];
        cwd = null;
        stdin = false;
      };
    };
  };
}
