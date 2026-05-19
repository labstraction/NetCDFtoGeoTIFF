import geopandas as gpd
import xarray as xr

# 1. Analisi GeoJSON
gdf = gpd.read_file('./data/ligurian-sea.json')
print("=== GEOINFO ===")
print(gdf.head(2)) # Mostra le prime 2 righe e i nomi delle colonne
print(gdf.crs)     # Mostra il sistema di riferimento

# 2. Analisi NetCDF
ds = xr.open_dataset('./data/ncdf-data.nc')
print("\n=== NETCDF INFO ===")
print(ds)          # Mostra le dimensioni, le coordinate e le variabili
