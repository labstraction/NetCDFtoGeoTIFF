import xarray as xr
import numpy as np
from scipy.interpolate import griddata
import rasterio
from rasterio.features import rasterize
import geopandas as gpd
import os


NC_FILE = './data/ncdf-data.nc'           
GEOJSON_FILE = './data/ligurian-sea.json' 
BASE_OUTPUT_DIR = 'output_geotiff'     
DEPTH_LEVEL = 1                   
RESOLUTION = 0.004

VARIABLES_TO_PROCESS = {
    "temperature": {"type": "scalar", "source": "temperature", "has_depth": True},
    "salinity":    {"type": "scalar", "source": "salinity",    "has_depth": True},
    "current_speed": {"type": "vector", "u_source": "u_velocity", "v_source": "v_velocity", "has_depth": True},
    "wind_speed":    {"type": "vector", "u_source": "wind_u",      "v_source": "wind_v",      "has_depth": False}
}

print("loading files...")
ds = xr.open_dataset(NC_FILE)
gdf = gpd.read_file(GEOJSON_FILE)

lon = ds['lon'].values
lat = ds['lat'].values
times = ds['time'].values

print("Creating grid...")
margin = 0.05
x_coords = np.arange(lon.min() - margin, lon.max() + margin, RESOLUTION)
y_coords = np.arange(lat.max() + margin, lat.min() - margin, -RESOLUTION)

cols = len(x_coords)
rows = len(y_coords)

xi, yi = np.meshgrid(x_coords, y_coords)

shapes = ((geom, 1) for geom in gdf.geometry)
transform = rasterio.transform.from_origin(x_coords.min(), y_coords.max(), RESOLUTION, RESOLUTION)
mask = rasterize(shapes=shapes, out_shape=(rows, cols), transform=transform, fill=0, dtype='uint8')

print(f"Elaborating {len(VARIABLES_TO_PROCESS)} variables...")

for var_name, config in VARIABLES_TO_PROCESS.items():
    
    out_dir = os.path.join(BASE_OUTPUT_DIR, var_name)
    os.makedirs(out_dir, exist_ok=True)
    
    print(f"Processing variable: {var_name}")

    for i, t in enumerate(times):
        time_str = np.datetime_as_string(t, unit='h').replace(':', '').replace('-', '').replace('T', '_')
        depth_str = f"_depth{DEPTH_LEVEL}" if config["has_depth"] else ""
        output_file = os.path.join(out_dir, f"{var_name}{depth_str}_{time_str}.tif")
        
        print(f"  Time {i+1}/{len(times)}: {time_str}", end="\r")

        if config["type"] == "scalar":
            if config["has_depth"]:
                data_slice = ds[config["source"]].sel(depth=DEPTH_LEVEL).isel(time=i).values
            else:
                data_slice = ds[config["source"]].isel(time=i).values
                
        elif config["type"] == "vector":
            if config["has_depth"]:
                u = ds[config["u_source"]].sel(depth=DEPTH_LEVEL).isel(time=i).values
                v = ds[config["v_source"]].sel(depth=DEPTH_LEVEL).isel(time=i).values
            else:
                u = ds[config["u_source"]].isel(time=i).values
                v = ds[config["v_source"]].isel(time=i).values
            
            data_slice = np.sqrt(u**2 + v**2)

        valid_mask = ~np.isnan(data_slice)
        if not np.any(valid_mask):
            continue 
            
        lon_valid = lon[valid_mask]
        lat_valid = lat[valid_mask]
        data_valid = data_slice[valid_mask]
        
        zi = griddata((lon_valid, lat_valid), data_valid, (xi, yi), method='linear')
        
        zi[mask == 0] = np.nan
        
        with rasterio.open(
            output_file,
            'w',
            driver='GTiff',
            height=rows,
            width=cols,
            count=1,
            dtype='float32',
            crs='EPSG:4326',
            transform=transform,
            nodata=np.nan
        ) as dst:
            dst.write(zi.astype(np.float32), 1)
            
    print(f"  Variabile {var_name} completata.      ") # Spazi per pulire la riga del \r

print("\nFinito! Tutti i GeoTIFF sono stati generati nelle rispettive cartelle.")
