{pkgs, ...}: {
  home.packages = with pkgs; [
    curl
    tmux
    htop
    tree
    ripgrep
    graphite-cli
    less
    fzf
    lazygit
    fd
    delta
  ];
}
