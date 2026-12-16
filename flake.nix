{
  inputs = {
    nixpkgs.url = "github:nixos/nixpkgs/nixpkgs-unstable";
    flake-parts.url = "github:hercules-ci/flake-parts";
    treefmt-nix.url = "github:numtide/treefmt-nix";
  };

  outputs =
    inputs:
    inputs.flake-parts.lib.mkFlake { inherit inputs; } {
      systems = [
        "x86_64-linux"
        "aarch64-darwin"
      ];

      imports = [
        inputs.treefmt-nix.flakeModule
      ];

      perSystem =
        { pkgs, ... }:
        {
          packages.default = pkgs.writeShellApplication {
            name = "gitm";
            runtimeInputs = with pkgs; [
              git
              python315
            ];
            text = builtins.readFile ./gitm;
          };

          treefmt = {
            projectRootFile = "flake.nix";
            programs.nixfmt.enable = true;
            programs.shfmt.enable = true;
            settings.formatter.shfmt.includes = [ "gitm" ];
          };

          devShells.default = pkgs.mkShell {
            packages = with pkgs; [
              bash
              git
              python315
            ];
          };
        };
    };
}
