{lib, ...}: let
  inherit (lib) mkOption types;
in {
  options.my.machine = {
    defaultTerminal = mkOption {
      type = types.str;
      default = "kitty";
      description = "Default terminal name exposed through the TERMINAL environment variable.";
    };

    gitEmail = mkOption {
      type = types.nullOr types.str;
      default = null;
      description = "Git user.email for this machine.";
    };

    gitName = mkOption {
      type = types.nullOr types.str;
      default = null;
      description = "Git user.name for this machine.";
    };

    githubUser = mkOption {
      type = types.nullOr types.str;
      default = null;
      description = "GitHub username for gh and GitHub-aware tools.";
    };

    homeConfigurationName = mkOption {
      type = types.nullOr types.str;
      default = null;
      description = "Name of the Home Manager configuration backing this machine.";
    };

    personal = lib.mkEnableOption "personal-only configuration";

    gitlabHost = mkOption {
      type = types.nullOr types.str;
      default = null;
      description = "GitLab host using the dedicated work SSH key.";
    };

    managesSystem = mkOption {
      type = types.bool;
      default = false;
      description = "Whether this host owns system-level nix-darwin state.";
    };
  };
}
