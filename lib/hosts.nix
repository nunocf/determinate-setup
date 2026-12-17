{
  my-macbook = {
    system = "aarch64-darwin";
    primaryUser = "nunocf";
    modules = [../hosts/my-macbook/configuration.nix];
    profile = import ../hosts/my-macbook/profile.nix;
  };

  # The work Mac: named after its hostname (`scutil --get LocalHostName`),
  # which is set on the machine, not here (networking.hostName stays unset,
  # checks/host-boundaries.nix). If the machine is renamed, rename this
  # attribute to match.
  nuno-rivero-macbook = {
    system = "aarch64-darwin";
    primaryUser = "nunocf";
    modules = [../hosts/rivero-macbook/configuration.nix];
    profile = import ../hosts/rivero-macbook/profile.nix;
  };
}
