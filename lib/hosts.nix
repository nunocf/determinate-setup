# Each host's modules and profile live in hosts/<name>/, named after the
# darwinConfigurations entry.
let
  mkHost = name: {
    system ? "aarch64-darwin",
    primaryUser ? "nunocf",
  }: {
    inherit system primaryUser;
    modules = [../hosts/${name}/configuration.nix];
    profile = import ../hosts/${name}/profile.nix;
  };
in
  builtins.mapAttrs mkHost {
    my-macbook = {};

    # The work Mac: named after its hostname (`scutil --get LocalHostName`),
    # which is set on the machine, not here (networking.hostName stays unset,
    # checks/host-boundaries.nix). If the machine is renamed, rename this
    # attribute and its hosts/ folder to match.
    nuno-rivero-macbook = {};
  }
