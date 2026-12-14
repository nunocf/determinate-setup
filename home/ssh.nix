{
  config,
  lib,
  ...
}: let
  # github.com is useful on every machine; kept in one place so work and
  # personal can't drift on it.
  githubHost = ''
    Host github.com
        HostName github.com
        IdentityFile ~/.ssh/id_ed25519
        AddKeysToAgent yes
        UseKeychain yes
  '';

  # Personal server — must never land on the work laptop, so it is only ever
  # referenced from the personal branch below.
  wineStoreHost = ''
    Host wine-store-prod
        HostName 100.65.38.84
        IdentitiesOnly yes
        User root
        IdentityFile ~/.ssh/id_ed25519
        AddKeysToAgent yes
        UseKeychain yes
  '';

  # Kept last so specific hosts always take precedence over the wildcard.
  defaults = ''
    Host *
        AddKeysToAgent yes
  '';

  machine = config.my.machine;
in {
  home.file.".ssh/config".text = lib.concatStringsSep "\n" (
    [githubHost]
    ++ lib.optional (machine.gitlabHost != null) ''
      Host ${machine.gitlabHost}
          User git
          IdentityFile ~/.ssh/id_ed25519_rivero
          IdentitiesOnly yes
          AddKeysToAgent yes
          UseKeychain yes
    ''
    ++ lib.optional machine.personal wineStoreHost
    ++ [defaults]
  );
}
