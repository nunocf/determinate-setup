{pkgs, ...}: {
  home.packages = with pkgs; [
    nodejs
    openssl
    tree-sitter
    nil
    biome
    rustup
    haskellPackages.cabal-fmt
    fourmolu
    statix
    alejandra
    stylua
    pgformatter
    prettierd
    markdownlint-cli2
  ];
}
