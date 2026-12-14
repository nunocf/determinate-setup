{
  home-manager,
  inputs,
  mkPkgs,
  nvf,
  self,
}: {
  host,
  name,
}: let
  machineSettings =
    host.profile
    // {
      homeConfigurationName = host.profile.homeConfigurationName or name;
    };
in
  home-manager.lib.homeManagerConfiguration {
    pkgs = mkPkgs host.system;

    modules =
      [
        nvf.homeManagerModules.default
        ../home
        {my.machine = machineSettings;}
      ]
      ++ (host.modules or []);

    extraSpecialArgs = {
      inherit inputs nvf self;
      inherit (host) primaryUser;
    };
  }
