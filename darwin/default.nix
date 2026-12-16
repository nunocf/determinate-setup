{
  config,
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
    inputs.determinate.darwinModules.default
    ./features.nix
    ./homebrew.nix
  ];

  # Determinate Nix owns the daemon and /etc/nix/nix.conf (flakes are on by
  # default); this writes /etc/nix/nix.custom.conf. Per-user caches such as
  # Rivero's live in ~/.config/nix/nix.conf, which stays out of Git.
  determinateNix.customSettings = {
    extra-substituters = ["https://devenv.cachix.org"];
    extra-trusted-public-keys = ["devenv.cachix.org-1:w1cLUi8dv3hnoSPGAuibQv+f9TZLr6cv/Hm9XgU50cw="];
  };
  # Let activation replace the installer-written file (it holds only trusted-users).
  environment.etc."nix/nix.custom.conf".knownSha256Hashes = [
    "37b851afd42e3c6512e2f473f9d95bdf98ff965583d4163d1a7e4487831facfe"
  ];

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
      # Ctrl+Space / Ctrl+Opt+Space: input-source switching (frees ^ Space for nvim)
      "60".enabled = false;
      "61".enabled = false;
    }
    # Cmd+Space / Cmd+Opt+Space: Spotlight and Finder search, handed to Raycast.
    // lib.optionalAttrs config.my.raycast.enable {
      "64".enabled = false;
      "65".enabled = false;
    };

  # Touch ID instead of a password for sudo (nix-switch, darwin-rebuild).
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
