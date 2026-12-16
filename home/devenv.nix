# devenv CLI from the pinned flake input (see flake.nix), the same on every Mac.
{
  inputs,
  pkgs,
  ...
}: {
  home.packages = [inputs.devenv.packages.${pkgs.stdenv.hostPlatform.system}.devenv];
}
