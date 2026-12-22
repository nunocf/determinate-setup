{
  description = "My system configuration";

  inputs = {
    # stable channel — tested, less likely to break on macOS
    nixpkgs.url = "github:nixos/nixpkgs/nixos-26.05";
    # manages configs
    home-manager.url = "github:nix-community/home-manager/release-26.05";
    home-manager.inputs.nixpkgs.follows = "nixpkgs";

    # system-level software and settings (macOS)
    # Release branch matching nixpkgs; master tracks nixpkgs-unstable.
    darwin.url = "github:nix-darwin/nix-darwin/nix-darwin-26.05";
    darwin.inputs.nixpkgs.follows = "nixpkgs";

    # Manages /etc/nix/nix.custom.conf for the Determinate Nix daemon.
    determinate.url = "https://flakehub.com/f/DeterminateSystems/determinate/3";

    # Homebrew is managed on the personal Mac only.
    nix-homebrew.url = "github:zhaofengli/nix-homebrew";

    # pinned to the commit we know builds — update deliberately, not on nix flake update
    nvf.url = "github:notashelf/nvf/8265ea062b4c37dc1b9846ec83bb8c9615048ef1";
    nvf.inputs.nixpkgs.follows = "nixpkgs";

    # devenv CLI pinned to the Venko monorepo's modules version (require_version: true
    # in its devenv.yaml). Bump the tag when the team bumps theirs. No nixpkgs follows,
    # so the build stays a cache hit on devenv.cachix.org.
    devenv.url = "github:cachix/devenv/v2.4.0";
  };

  outputs = {
    self,
    darwin,
    nixpkgs,
    nvf,
    ...
  } @ inputs: let
    inherit (nixpkgs) lib;

    hosts = import ./lib/hosts.nix;
    pkgsLib = import ./lib/pkgs.nix {inherit nixpkgs;};
    inherit (pkgsLib) mkPkgs unfreePackageNames;

    mkDarwinHost = import ./lib/mk-darwin-host.nix {
      inherit darwin inputs nvf self unfreePackageNames;
    };

    systems = lib.unique (lib.mapAttrsToList (_: host: host.system) hosts);
    forAllSystems = lib.genAttrs systems;
    hostsFor = system: lib.filterAttrs (_: host: host.system == system) hosts;
  in {
    # darwin-rebuild build --flake .#<name>, or `nh darwin switch -H <name>`
    darwinConfigurations = lib.mapAttrs (name: host:
      mkDarwinHost {inherit host name;})
    hosts;

    formatter = forAllSystems (system: (mkPkgs system).alejandra);

    checks = forAllSystems (system: let
      pkgs = mkPkgs system;
    in
      (import ./checks/treesitter-injections.nix {inherit pkgs;})
      // {lint = import ./checks/lint.nix {inherit pkgs;};}
      // {work-routine = import ./checks/work-routine.nix {inherit pkgs;};}
      // lib.concatMapAttrs (name: host: let
        hm = self.darwinConfigurations.${name}.config.home-manager.users.${host.primaryUser};
      in {
        "${name}-build" = self.darwinConfigurations.${name}.system;
        "${name}-tools" = import ./checks/tools.nix {inherit pkgs name hm;};
        "${name}-editor" = import ./checks/editor.nix {inherit pkgs name hm;};
      })
      (hostsFor system)
      // lib.optionalAttrs (system == "aarch64-darwin") {
        host-boundaries = import ./checks/host-boundaries.nix {
          inherit pkgs;
          inherit (self) darwinConfigurations;
        };
      });

    devShells = forAllSystems (system:
      import ./lib/dev-shells.nix {
        pkgs = mkPkgs system;
      });

    apps = forAllSystems (system:
      import ./lib/apps.nix {
        pkgs = mkPkgs system;
        hosts = hostsFor system;
      });
  };
}
