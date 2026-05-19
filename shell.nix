{ pkgs ? import <nixpkgs> {} }:

pkgs.mkShell {
  buildInputs = with pkgs; [
    # Python con tutti i pacchetti necessari forniti da nixpkgs
    (python3.withPackages (ps: with ps; [
      geopandas
      xarray
      netcdf4
      scipy
      rasterio
      matplotlib
    ]))
    
    # Utility di sistema se servono
    gdal # Utile per avere gdalinfo ecc da terminale
  ];

  # Variabili d'ambiente per far funzionare Python e GDAL su NixOS
  shellHook = ''
    export PROJ_LIB=${pkgs.proj}/share/proj
  '';
}
