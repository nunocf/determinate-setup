{
  pkgs,
  primaryUser,
  inputs,
  ...
}: {
  networking.hostName = "my-macbook";

  imports = [../../darwin/settings.nix ../../darwin/homebrew.nix inputs.nix-homebrew.darwinModules.nix-homebrew];
  nix-homebrew = {
    enable = true;
    autoMigrate = true;
    user = primaryUser;
  };
  environment.systemPath = ["/opt/homebrew/bin"];
  users.users.${primaryUser}.shell = pkgs.zsh;

  home-manager.backupFileExtension = "backup";

  # host-specific home-manager configuration
  home-manager.users.${primaryUser} = {
    home.packages = [pkgs.devenv];

    programs = {
      zsh = {
        initContent = ''
          # Source shell functions
          source ${./shell-functions.sh}
          export SOPS_AGE_KEY_FILE="$HOME/.config/sops/age/keys.txt"

          if [ -e "$HOME/.nix-profile/etc/profile.d/hm-session-vars.sh" ]; then
            . "$HOME/.nix-profile/etc/profile.d/hm-session-vars.sh"
          fi

        '';
      };
    };
  };
}
