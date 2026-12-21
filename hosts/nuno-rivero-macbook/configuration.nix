{primaryUser, ...}: let
  inherit (import ../../lib/identities.nix) personal work;
in {
  # Kept exactly as the Determinate installer set it: the Rivero cache lives in
  # ~/.config/nix/nix.conf, and the daemon only honours a user's extra
  # substituters when that user is trusted. Change only with Rivero infra.
  determinateNix.customSettings.trusted-users = ["root" primaryUser];

  home-manager.users.${primaryUser} = {
    # The scheduled morning brief and evening wrap of my work notebook.
    imports = [../../home/work-routine];

    # Personal projects and this config keep the personal author and key.
    programs.git.includes =
      map (condition: {
        inherit condition;
        contents.user = {
          inherit (personal) email;
          signingKey = "${personal.sshKey}.pub";
        };
      }) [
        "gitdir:~/src/personal/"
        "gitdir:~/.config/nix/.git"
      ];

    programs.ssh.settings."gitlab.com" = {
      User = "git";
      IdentityFile = work.sshKey;
      IdentitiesOnly = true;
    };
  };
}
