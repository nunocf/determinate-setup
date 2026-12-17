{
  pkgs,
  primaryUser,
  ...
}: let
  inherit (import ../../lib/identities.nix) personal;
in {
  networking.hostName = "my-macbook";

  imports = [../../darwin/settings.nix];

  my = {
    homebrew.enable = true;
    raycast.enable = true;
  };

  homebrew = {
    casks = [
      # OS enhancements
      "aerospace"
      "cleanshot"
      "hiddenbar"
      "betterdisplay"

      # messaging
      "slack"
      "whatsapp"

      # other
      "1password"
      "protonvpn"
    ];
    taps = ["nikitabobko/tap"];
  };

  users.users.${primaryUser}.shell = pkgs.zsh;

  home-manager.backupFileExtension = "backup";

  home-manager.users.${primaryUser} = {
    # Personal servers never land on the work Mac.
    programs.ssh.settings.wine-store-prod = {
      HostName = "100.65.38.84";
      User = "root";
      IdentitiesOnly = true;
      IdentityFile = personal.sshKey;
    };
  };
}
