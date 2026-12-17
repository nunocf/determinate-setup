{pkgs}: {
  enable = true;
  setupOpts = {
    dashboard = import ./dashboard.nix {inherit pkgs;};
    bigfile.enabled = true;
    quickfile.enabled = true;
    notifier.enabled = true;
    indent.enabled = true;
    scope.enabled = true;
    # On: signs, marks and folds in one column (gitsigns right of the number).
    statuscolumn.enabled = true;
    picker.enabled = true;
    explorer.enabled = true;
    lazygit.enabled = true;
    input.enabled = true;
  };
}
