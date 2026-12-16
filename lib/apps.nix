# `nix run .#check`, plus build-<host> and switch-<host> for every host.
{
  pkgs,
  hosts,
}: let
  inherit (pkgs) lib;

  mkApp = name: description: text: let
    package = pkgs.writeShellApplication {
      inherit name;
      runtimeInputs = [pkgs.nix];
      text = ''
        flake_ref="''${NIX_CONFIG_FLAKE:-$HOME/.config/nix}"
        ${text}
      '';
    };
  in {
    type = "app";
    program = "${package}/bin/${name}";
    meta.description = description;
  };

  hostApps = host: {
    "build-${host}" = mkApp "nix-config-build-${host}" "Build the ${host} nix-darwin system without switching." ''
      nix build "$flake_ref#darwinConfigurations.${host}.system" --no-link
    '';
    "switch-${host}" = mkApp "nix-config-switch-${host}" "Switch the ${host} nix-darwin system." ''
      sudo darwin-rebuild switch --flake "$flake_ref#${host}"
    '';
  };
in
  lib.concatMapAttrs (host: _: hostApps host) hosts
  // rec {
    check = mkApp "nix-config-check" "Run the full flake check for this Nix configuration." ''
      nix flake check "$flake_ref"
    '';
    default = check;
  }
