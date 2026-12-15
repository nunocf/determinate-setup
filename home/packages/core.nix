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
    treemd # markdown navigator: heading tree, file#anchor links, stdin
  ];
}
