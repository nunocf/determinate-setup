{
  darwin,
  inputs,
  nvf,
  self,
  unfreePackageNames,
}: {
  host,
  name,
}:
darwin.lib.darwinSystem {
  inherit (host) system;

  modules = [../darwin] ++ (host.modules or []);

  specialArgs = {
    inherit inputs nvf self unfreePackageNames;
    inherit (host) primaryUser;
    machineSettings = host.profile // {flakeHost = name;};
  };
}
