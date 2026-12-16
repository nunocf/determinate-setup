{lib, ...}: let
  inherit (lib) mkOption types;
in {
  options.my.machine = {
    flakeHost = mkOption {
      type = types.str;
      description = "Name of this machine's darwinConfigurations entry.";
    };

    defaultTerminal = mkOption {
      type = types.str;
      default = "kitty";
      description = "Default terminal name exposed through the TERMINAL environment variable.";
    };

    identity = mkOption {
      description = "Default git and SSH identity for this machine (see lib/identities.nix).";
      type = types.submodule {
        options = {
          name = mkOption {type = types.str;};
          email = mkOption {type = types.str;};
          githubUser = mkOption {
            type = types.nullOr types.str;
            default = null;
          };
          sshKey = mkOption {
            type = types.str;
            description = "Private key path; its .pub is also the commit signing key.";
          };
        };
      };
    };
  };
}
