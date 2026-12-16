# Interactive CLI tools that need shell integration or config, not just a package.
let
  c = (import ../lib/theme.nix).colors;
in {
  programs.fzf = {
    enable = true;
    enableZshIntegration = true; # Ctrl-T files, Alt-C dirs (Ctrl-R is atuin's)
    defaultCommand = "fd --type f --hidden --follow --exclude .git";
    fileWidgetCommand = "fd --type f --hidden --follow --exclude .git";
    changeDirWidgetCommand = "fd --type d --hidden --follow --exclude .git";
    defaultOptions = [
      "--height 60%"
      "--layout=reverse"
      "--border=rounded"
      "--preview-window=right,60%,border-left"
    ];
    colors = {
      inherit (c) fg;
      bg = "-1";
      hl = c.green;
      "fg+" = c.fg;
      "bg+" = c.bg1;
      "hl+" = c.aqua;
      info = c.blue;
      prompt = c.orange;
      pointer = c.red;
      marker = c.yellow;
      spinner = c.green;
      header = c.grey;
      border = c.grey;
      gutter = "-1";
    };
  };

  # Searchable shell history on Ctrl-R. Local only: no account, no sync.
  # The up arrow stays with zsh-history-substring-search.
  programs.atuin = {
    enable = true;
    enableZshIntegration = true;
    flags = ["--disable-up-arrow"];
    settings = {
      auto_sync = false;
      update_check = false;
      style = "compact";
      inline_height = 20;
    };
  };

  # ls replacement; the zsh integration provides ls/ll/la/lt/lla.
  programs.eza = {
    enable = true;
    enableZshIntegration = true;
    git = true;
    icons = "auto";
  };

  programs.bat = {
    enable = true;
    config.theme = "ansi"; # follow kitty's Everforest colours
  };

  programs.jq.enable = true;
  programs.btop.enable = true;
}
