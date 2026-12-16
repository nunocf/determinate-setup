let
  c = (import ../lib/theme.nix).colors;
in {
  programs.lazygit = {
    enable = true;
    settings = {
      gui = {
        border = "rounded";
        theme = {
          selectedLineBgColor = [c.bg2];
          selectedRangeBgColor = [c.bg2];
          inactiveBorderColor = [c.grey];
          activeBorderColor = [c.green];
          optionsTextColor = [c.yellow];
          cherryPickedCommitBgColor = [c.bg1];
          cherryPickedCommitFgColor = [c.green];
          markedBaseCommitBgColor = [c.bg1];
          markedBaseCommitFgColor = [c.yellow];
          unstagedChangesColor = [c.red];
          defaultFgColor = [c.fg];
          searchingActiveBorderColor = [c.orange];
        };
        authorColors."*" = c.fg;
        branchColorPatterns.".*" = c.yellow;
      };
      git.pagers = [
        {
          colorArg = "always";
          pager = "delta --dark --paging=never --side-by-side --line-numbers";
        }
      ];
    };
  };
}
