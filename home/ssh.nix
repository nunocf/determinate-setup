# Shared SSH hosts. Host-only entries (personal servers, the work GitLab) are
# added from hosts/<name>/configuration.nix and merge in here.
_: {
  programs.ssh = {
    enable = true;
    enableDefaultConfig = false;
    settings = {
      "github.com" = {
        HostName = "github.com";
        # GitHub always uses its own key, on the work Mac too.
        IdentityFile = (import ../lib/identities.nix).personal.sshKey;
      };

      # Written last; ssh uses the first value it finds, so the specific
      # blocks win.
      "*" = {
        AddKeysToAgent = "yes";
        # UseKeychain exists only in Apple's ssh; without this, any other ssh
        # (Nix's openssh, e.g. from a dev shell) rejects the whole file.
        IgnoreUnknown = "UseKeychain";
        UseKeychain = "yes";
      };
    };
  };
}
