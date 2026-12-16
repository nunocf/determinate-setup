{
  config,
  pkgs,
  lib,
  primaryUser,
  ...
}: let
  machine = config.my.machine;
in {
  imports = [
    ./machine-profile.nix
    ./packages.nix
    ./git.nix
    ./shell.nix
    ./kitty.nix
    ./zoxide.nix
    ./nvf.nix
    ./lazygit.nix
    ./direnv.nix
    ./devenv.nix
    ./cli.nix
    ./ssh.nix
  ];

  programs.home-manager.enable = true;
  manual.manpages.enable = false;

  targets.darwin = lib.mkIf pkgs.stdenv.hostPlatform.isDarwin {
    linkApps.enable = false;
    copyApps.enable = true;
  };

  home = {
    username = primaryUser;
    homeDirectory = "/Users/${primaryUser}";
    # User-installed tools land here.
    sessionPath = ["$HOME/.local/bin"];
    stateVersion = "25.05";
    sessionVariables = {
      # shared environment variables
      EDITOR = "nvim";
      TERMINAL = machine.defaultTerminal;
      PAGER = "less";
      BROWSER = "open";
      # zoxide's doctor misfires in non-interactive agent shells.
      _ZO_DOCTOR = "0";
    };
    # create .hushlogin file to suppress login messages
    file.".hushlogin".text = "";
  };
}
