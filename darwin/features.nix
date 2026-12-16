# Per-host feature switches. Hosts turn these on in their configuration.nix;
# shared modules read them instead of asking "is this the personal Mac?".
{lib, ...}: {
  options.my = {
    homebrew.enable = lib.mkEnableOption "Homebrew (via nix-homebrew) for GUI apps";
    raycast.enable = lib.mkEnableOption "Raycast in place of Spotlight on Cmd+Space";
  };
}
