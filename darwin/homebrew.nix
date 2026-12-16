{
  config,
  inputs,
  lib,
  primaryUser,
  ...
}: let
  cfg = config.my;
in {
  imports = [inputs.nix-homebrew.darwinModules.nix-homebrew];

  config = lib.mkIf cfg.homebrew.enable {
    nix-homebrew = {
      enable = true;
      autoMigrate = true;
      user = primaryUser;
    };

    environment.systemPath = ["/opt/homebrew/bin"];

    homebrew = {
      enable = true;

      onActivation = {
        autoUpdate = false;
        upgrade = false;
        cleanup = "none";
      };

      caskArgs.no_quarantine = true;
      global.brewfile = true;

      # Homebrew for GUI apps, nixpkgs for CLI tools. Hosts add their own casks.
      casks = lib.optional cfg.raycast.enable "raycast";
    };
  };
}
