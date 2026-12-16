{pkgs, ...}: {
  home.packages = with pkgs; [
    curl
    htop
    tree
    ripgrep
    graphite-cli
    less
    fd
    treemd # markdown navigator: heading tree, file#anchor links, stdin
  ];
}
