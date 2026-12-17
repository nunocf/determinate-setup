{config, ...}: let
  machine = config.my.machine;
  flake = "${config.home.homeDirectory}/.config/nix";
in {
  programs.zsh = {
    enable = true;
    enableCompletion = true;
    autosuggestion.enable = true;
    syntaxHighlighting.enable = true;
    historySubstringSearch.enable = true;
    history = {
      expireDuplicatesFirst = true;
      ignoreDups = true;
      ignoreSpace = true;
      save = 20000;
      size = 20000;
      share = true;
      append = true;
    };

    # ls/la/ll come from eza (home/cli.nix).
    shellAliases = {
      ".." = "cd ..";
      # nh shows a package diff and asks before switching; run nix-check before
      # committing. --diff always: nh's default (auto) shows it only while the
      # hostname matches the configuration name, which IT can change. The flake
      # path is explicit, so it works in shells without NH_FLAKE (home-manager
      # loads its session variables once per process tree). --no-nom: the
      # bundled nix-output-monitor cannot parse Determinate Nix 3's newer log
      # messages and prints an error for each one.
      nix-switch = "nh darwin switch ${flake} -H ${machine.flakeHost} --diff always --ask --no-nom";
      nix-check = "nix flake check ${flake}";
    };

    initContent = ''
      # cd to the root of the current git repository
      cdroot() {
        local root
        root=$(git rev-parse --show-toplevel 2>/dev/null) || {
          echo "Not in a git repository" >&2
          return 1
        }
        cd "$root"
      }
    '';
  };

  # NH_FLAKE points nh at this checkout.
  programs.nh = {
    enable = true;
    inherit flake;
  };

  programs.starship = {
    enable = true;
    settings = {
      add_newline = false;
      command_timeout = 1000;
      format = "$directory$git_branch$git_status$fill$cmd_duration$line_break$character";
      fill.symbol = " ";
      character = {
        success_symbol = "[λ](bold green)";
        error_symbol = "[λ](bold red)";
        vimcmd_symbol = "[Ν](bold blue)";
      };
      directory = {
        style = "bold blue";
        truncation_length = 3;
        truncate_to_repo = true;
        read_only = " 󰌾";
      };
      git_branch = {
        symbol = " ";
        style = "bold green";
      };
      git_status = {
        style = "yellow";
      };
      cmd_duration = {
        min_time = 500;
        style = "italic bright-black";
        format = "[$duration]($style)";
      };
    };
  };
}
