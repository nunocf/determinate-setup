{pkgs, ...}: {
  home.packages = with pkgs; [
    pngpaste
    imagemagick
    ghostscript
    defaultbrowser
  ];
}
