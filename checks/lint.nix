# Formatting and Nix lints over the whole repo, as part of `nix flake check`.
{pkgs}:
pkgs.runCommand "lint" {
  nativeBuildInputs = with pkgs; [alejandra deadnix statix];
} ''
  cd ${../.}
  alejandra --check --quiet .
  deadnix --fail .
  statix check .
  touch "$out"
''
