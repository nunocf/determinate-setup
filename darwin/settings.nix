{...}: {
  # Personal-Mac-only defaults. On the work Mac, login-window policy belongs to
  # the MDM (Swif). Shared look-and-feel settings live in darwin/default.nix.
  system.defaults.loginwindow = {
    GuestEnabled = false;
    DisableConsoleAccess = true;
  };
}
