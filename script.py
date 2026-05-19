import xarray as xr
import numpy as np
from scipy.interpolate import griddata
import rasterio
from rasterio.features import rasterize
import geopandas as gpd
import os

# ==========================================

NC_FILE = './data/ncdf-data.nc'           
GEOJSON_FILE = './data/ligurian-sea.json' 
OUTPUT_DIR = 'output_geotiff'     
VARIABLE = 'temperature'          
DEPTH_LEVEL = 1                   
RESOLUTION = 0.004
# ==========================================

os.makedirs(OUTPUT_DIR, exist_ok=True)

ds = xr.open_dataset(NC_FILE)
gdf = gpd.read_file(GEOJSON_FILE)

lon = ds['lon'].values
lat = ds['lat'].values

times = ds['time'].values

# ==========================================

margin = 0.05
x_coords = np.arange(lon.min() - margin, lon.max() + margin, RESOLUTION)
y_coords = np.arange(lat.max() + margin, lat.min() - margin, -RESOLUTION) 

# Calcola righe e colonne prima della meshgrid
cols = len(x_coords)
rows = len(y_coords)

# Crea la griglia 2D per l'interpolazione
xi, yi = np.meshgrid(x_coords, y_coords)

# Crea la maschera dei triangoli usando il GeoJSON
# Ora usiamo (rows, cols) che sono le dimensioni ESATTE
shapes = ((geom, 1) for geom in gdf.geometry)
transform = rasterio.transform.from_origin(x_coords.min(), y_coords.max(), RESOLUTION, RESOLUTION)
mask = rasterize(shapes=shapes, out_shape=(rows, cols), transform=transform, fill=0, dtype='uint8')

# ==========================================
# 3. CICLO SUL TEMPO E INTERPOLAZIONE
# ==========================================
print(f"Inizio interpolazione per {len(times)} step temporali...")

for i, t in enumerate(times):
    time_str = np.datetime_as_string(t, unit='h').replace(':', '').replace('-', '').replace('T', '_')
    output_file = os.path.join(OUTPUT_DIR, f"{VARIABLE}_depth{DEPTH_LEVEL}_{time_str}.tif")
    
    print(f"Processando time {i+1}/{len(times)}: {time_str} -> {output_file}")

    # Estrai il dato per questo tempo e questa profondità
    # .sel(depth=DEPTH_LEVEL) seleziona il livello, .values lo trasforma in array numpy
    data_slice = ds[VARIABLE].sel(depth=DEPTH_LEVEL).isel(time=i).values
    
    # Rimuovi eventuali NaN (celle asciutte o fuori dominio nel modello)
    valid_mask = ~np.isnan(data_slice)
    lon_valid = lon[valid_mask]
    lat_valid = lat[valid_mask]
    data_valid = data_slice[valid_mask]
    
    # Interpolazione: linear per superfici smussate
    zi = griddata((lon_valid, lat_valid), data_valid, (xi, yi), method='linear')
    
    # Applichiamo la maschera: tutto ciò che è fuori dai triangoli (0 nella maschera) diventa NaN
    zi[mask == 0] = np.nan
    
     # ==========================================
    # 4. SALVATAGGIO GEOTIFF
    # ==========================================
    with rasterio.open(
        output_file,
        'w',
        driver='GTiff',
        height=rows,      # Usa rows e cols definiti prima
        width=cols,
        count=1,
        dtype='float32',
        crs='EPSG:4326',
        transform=transform,
        nodata=np.nan
    ) as dst:
        dst.write(zi.astype(np.float32), 1)

print("Finito! Tutti i GeoTIFF sono stati generati.")
