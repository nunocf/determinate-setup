{
  nvf,
  inputs,
  lib,
  self,
  primaryUser,
  machineSettings,
  unfreePackageNames,
  ...
}: {
  imports = [
    inputs.home-manager.darwinModules.home-manager
  ];

  # nix config
  nix = {
    settings = {
      experimental-features = [
        "nix-command"
        "flakes"
      ];
      # disabled due to https://github.com/NixOS/nix/issues/7273
      # auto-optimise-store = true;
    };
    enable = false; # using determinate installer
  };

  nixpkgs.config.allowUnfreePredicate = pkg:
    builtins.elem (lib.getName pkg) unfreePackageNames;

  documentation.enable = false;

  # home-manager config
  home-manager = {
    useGlobalPkgs = true;
    useUserPackages = true;
    users.${primaryUser} = {
      imports = [
        nvf.homeManagerModules.default
        ../home
        {my.machine = machineSettings;}
      ];
    };
    extraSpecialArgs = {
      inherit inputs self primaryUser;
    };
  };

  # macOS-specific settings
  system.primaryUser = primaryUser;
  system.stateVersion = 6;
  system.configurationRevision = self.rev or self.dirtyRev or null;
  users.users.${primaryUser}.home = "/Users/${primaryUser}";
  environment.pathsToLink = ["/Applications"];
}
