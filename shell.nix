{ pkgs ? import <nixpkgs> {} }:
pkgs.mkShell {
  packages = [
    (pkgs.python3.withPackages (ps: [ ps.selenium ]))
    pkgs.poppler-utils
    pkgs.chromium
    pkgs.chromedriver
    pkgs.git
    pkgs.nodejs
  ];
}
