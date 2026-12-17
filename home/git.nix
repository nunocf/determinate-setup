{config, ...}: let
  identity = config.my.machine.identity;
in {
  programs.git = {
    enable = true;

    lfs.enable = true;

    # SSH commit signing with the identity's key. Register the .pub as a
    # *signing* key on GitHub/GitLab to get "Verified" badges.
    signing = {
      format = "ssh";
      key = "${identity.sshKey}.pub";
      signByDefault = true;
    };

    settings = {
      user = {inherit (identity) name email;};
      alias = {
        aa = "add --all";
        ap = "add --patch";
        amend = "commit --amend";
        ci = "commit";
        co = "checkout";
        dc = "diff --cached";
        di = "diff";
        glog = "log --oneline";
        root = "rev-parse --show-toplevel";
        st = "status";
        yoda = "push --force-with-lease";
        sw = "switch"; # modern replacement for checkout-to-switch
        swc = "switch -c"; # create and switch in one
        unstage = "reset HEAD --"; # undo a staged file
        last = "log -1 HEAD"; # quick look at last commit
        stack = "log --oneline --graph --all --decorate"; # visualise branches
      };
      github =
        if identity.githubUser != null
        then {user = identity.githubUser;}
        else {};
      init = {
        defaultBranch = "main";
      };
      # Rebase
      rebase.updateRefs = true;
      rebase.autoStash = true;

      # Pull & push
      pull.rebase = true;
      push.autoSetupRemote = true;

      # Merge
      merge.conflictStyle = "zdiff3";
      rerere.enabled = true;

      # Diff
      diff.algorithm = "histogram";
      diff.colorMoved = "default";

      # Fetch
      fetch.prune = true;
      fetch.fsckObjects = true;

      # Commit
      commit.verbose = true;

      # Branch / tag display
      branch.sort = "-committerdate";
      tag.sort = "version:refname";
      column.ui = "auto";

      # Performance
      core.untrackedCache = true;

      # Safety
      transfer.fsckObjects = true;
      receive.fsckObjects = true;

      # Convenience
      help.autocorrect = "prompt";
      log.date = "iso";
    };

    ignores = [
      "**/.DS_STORE"
      # Notebook proposals from Claude sessions, promoted into ~/dev/myzk
      # by hand (riveropkgs users/nunocf, the zk profile's drop folder).
      ".zk-drop/"
    ];
  };

  # Pager for git diff/log/show (lazygit sets its own side-by-side pager).
  programs.delta = {
    enable = true;
    enableGitIntegration = true;
    options = {
      navigate = true;
      line-numbers = true;
      dark = true;
    };
  };

  programs.gh = {
    enable = true;
    gitCredentialHelper = {
      enable = true;
      # This ensures 'gh' handles auth for these specific hosts
      hosts = ["https://github.com" "https://gist.github.com"];
    };
    settings = {
      browser = "open";
      git_protocol = "ssh";
    };
  };
}
