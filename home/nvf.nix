{
  pkgs,
  lib,
  ...
}: let
  inherit (lib.hm.dag) entryAfter;
  dexterPkg = pkgs.callPackage ./nvim/lsp/languages/elixir/dexter.nix {};
in {
  home.file.".config/nvim/queries/haskell/injections.scm".source = ./nvim/queries/haskell/injections.scm;
  home.file.".config/nvim/queries/nix/injections.scm".source = ./nvim/queries/nix/injections.scm;

  programs.nvf = {
    enable = true;
    settings.vim = {
      theme = {
        enable = true;
        name = "everforest";
        style = "hard";
      };

      extraLuaFiles = [
        # ── Core editor config ─────────────────────────────────────────────
        ./nvim/config/core.lua
        ./nvim/config/session.lua
        ./nvim/config/filetypes.lua
        ./nvim/config/diagnostics.lua
        # ── LSP ───────────────────────────────────────────────────────────
        (import ./nvim/lsp/path-first.nix {inherit pkgs;})
        ./nvim/lsp/commands.lua
        ./nvim/lsp/languages/haskell/config.lua
        (import ./nvim/lsp/languages/elixir/dexter-lsp.nix {inherit pkgs dexterPkg;})
        # ── Plugin setup ──────────────────────────────────────────────────
        ./nvim/dropbar.lua
        ./nvim/render-markdown.lua
        ./nvim/img-clip.lua
      ];

      luaConfigRC.haskell-tools-cleanup =
        entryAfter ["haskell-tools-nvim"]
        (builtins.readFile ./nvim/lsp/languages/haskell/hls-cleanup.lua);

      additionalRuntimePaths = ["~/.config/nvim"];
      extraPackages = [dexterPkg];

      startPlugins = [
        pkgs.vimPlugins."dropbar-nvim"
        pkgs.vimPlugins.render-markdown-nvim
        pkgs.vimPlugins.img-clip-nvim
      ];

      highlight = import ./nvim/highlights.nix;
      options = import ./nvim/options.nix;

      globals = {
        mapleader = ",";
        html_indent_autotags = "html,body,head";
        html_indent_script1 = "inc";
        html_indent_style1 = "inc";
        disable_autoformat = false;
        diagnostic_hover_enabled = false;
      };

      keymaps = import ./nvim/keymaps.nix;
      autocmds = import ./nvim/autocmds.nix {inherit lib;};
      viAlias = true;
      vimAlias = true;

      diagnostics = import ./nvim/diagnostics.nix {inherit pkgs lib;};
      lsp = import ./nvim/lsp;
      languages = import ./nvim/lsp/languages;
      treesitter = import ./nvim/treesitter.nix {inherit pkgs;};
      formatter.conform-nvim = import ./nvim/formatters.nix {inherit pkgs lib;};

      autopairs.nvim-autopairs = import ./nvim/autopairs.nix;
      autocomplete.blink-cmp = import ./nvim/blink-cmp.nix;
      lineNumberMode = "number";

      visuals = import ./nvim/visuals.nix;
      ui.noice = import ./nvim/noice.nix;
      tabline.nvimBufferline = import ./nvim/bufferline.nix {inherit lib;};
      terminal.toggleterm = import ./nvim/toggleterm.nix;
      binds.whichKey = import ./nvim/which-key.nix;
      statusline.lualine = import ./nvim/lualine.nix;

      utility = {
        motion.flash-nvim = import ./nvim/flash.nix;
        surround.enable = true;
        sleuth.enable = true;
        oil-nvim = {
          enable = true;
          setupOpts = {
            skip_confirm_for_simple_edits = true;
            default_file_explorer = true;
            float = {
              padding = 2;
              max_width = 90;
              max_height = 30;
            };
          };
        };
        snacks-nvim = import ./nvim/snacks-nvim.nix {inherit pkgs;};
        direnv.enable = true;
      };

      git.gitsigns = import ./nvim/gitsigns.nix;
      mini = import ./nvim/mini.nix;
    };
  };
}
