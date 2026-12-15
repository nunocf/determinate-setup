{
  my-macbook = {
    type = "darwin";
    system = "aarch64-darwin";
    primaryUser = "nunocf";
    modules = [../hosts/my-macbook/configuration.nix];
    profile = import ../hosts/my-macbook/profile.nix;
  };

  rivero-macbook = {
    type = "darwin";
    system = "aarch64-darwin";
    primaryUser = "nunocf";
    modules = [../hosts/rivero-macbook/configuration.nix];
    profile = import ../hosts/rivero-macbook/profile.nix;
  };
}
