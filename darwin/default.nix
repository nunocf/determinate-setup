{
  nvf,
  inputs,
  lib,
  self,
  primaryUser,
  machineSettings,
  unfreePackageNames,
  ...
}: {
  imports = [
    inputs.home-manager.darwinModules.home-manager
  ];

  # nix config
  nix = {
    settings = {
      experimental-features = [
        "nix-command"
        "flakes"
      ];
      # disabled due to https://github.com/NixOS/nix/issues/7273
      # auto-optimise-store = true;
    };
    enable = false; # using determinate installer
  };

  nixpkgs.config.allowUnfreePredicate = pkg:
    builtins.elem (lib.getName pkg) unfreePackageNames;

  documentation.enable = false;

  # home-manager config
  home-manager = {
    useGlobalPkgs = true;
    useUserPackages = true;
    users.${primaryUser} = {
      imports = [
        nvf.homeManagerModules.default
        ../home
        {my.machine = machineSettings;}
      ];
    };
    extraSpecialArgs = {
      inherit inputs self primaryUser;
    };
  };

  # Finder preferences shared by every Mac (personal-only defaults stay in
  # darwin/settings.nix, which only my-macbook imports).
  system.defaults.finder = {
    AppleShowAllFiles = true; # hidden files
    AppleShowAllExtensions = true; # file extensions
    _FXShowPosixPathInTitle = true; # title bar full path
    ShowPathbar = true; # breadcrumb nav at bottom
    ShowStatusBar = true; # file count & disk space
  };

  # Look and feel shared by every Mac.
  system.startup.chime = false;

  system.defaults.NSGlobalDomain = {
    NSAutomaticSpellingCorrectionEnabled = false;
    NSAutomaticCapitalizationEnabled = false;
    NSAutomaticPeriodSubstitutionEnabled = false;
    NSAutomaticWindowAnimationsEnabled = false;
    ApplePressAndHoldEnabled = true;
    AppleShowAllExtensions = true; # Finder reads this global key for file extensions
  };

  # Kept in one place on purpose: CustomUserPreferences merges shallowly, so a
  # second definition of com.apple.symbolichotkeys in another module would
  # replace this one rather than add to it.
  system.defaults.CustomUserPreferences."com.apple.symbolichotkeys".AppleSymbolicHotKeys =
    {
      # Ctrl+Space / Ctrl+Opt+Space: input-source switching (frees ^ Space for tmux/nvim)
      "60".enabled = false;
      "61".enabled = false;
    }
    # Cmd+Space / Cmd+Opt+Space: Spotlight and Finder search. Only where Raycast
    # takes Cmd+Space over (the personal Mac).
    // lib.optionalAttrs (machineSettings.personal or false) {
      "64".enabled = false;
      "65".enabled = false;
    };

  # Touch ID instead of a password for sudo (nix-switch, darwin-rebuild).
  # reattach makes it work inside tmux too.
  security.pam.services.sudo_local = {
    touchIdAuth = true;
    reattach = true;
  };

  # macOS-specific settings
  system.primaryUser = primaryUser;
  system.stateVersion = 6;
  system.configurationRevision = self.rev or self.dirtyRev or null;
  users.users.${primaryUser}.home = "/Users/${primaryUser}";
  environment.pathsToLink = ["/Applications"];
}
