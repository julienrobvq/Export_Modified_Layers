import os
import sqlite3
import geopandas as gpd
import sys

# parametres

gpkg = sys.argv[1]
export = sys.argv[2]

# de facon optionnelle on peut forcer les couches à exporter
couches_forcees = [
    "Evenement_ee0f416a_414c_4808_90c1_361faec47bc2"
]

os.makedirs(os.path.dirname(export), exist_ok=True)

# couches modifiees

conn = sqlite3.connect(gpkg)
c = conn.cursor()
c.execute("""
SELECT DISTINCT l.qgis_id
FROM log_layer_ids l
WHERE l.id IN (
    SELECT layer_id FROM log_added_features
    UNION
    SELECT layer_id FROM log_feature_updates
    UNION
    SELECT layer_id FROM log_removed_features
)
""")
couches_modifiees = [r[0] for r in c.fetchall()]
conn.close()

# union des couches dans un gpkg
couches = sorted(set(couches_modifiees) | set(couches_forcees))

if not couches:
    raise Exception("Aucune couche à exporter.")

print(f"{len(couches)} couches à exporter")

# couches spatiales
premiere_spatiale = None
for couche in couches:
    try:
        gdf = gpd.read_file(gpkg, layer=couche)
        if "geometry" in gdf.columns and len(gdf) > 0:
            premiere_spatiale = couche
            break
    except Exception:
        continue

if not premiere_spatiale:
    raise Exception("Aucune couche spatiale trouvée.")

print(f"Couche spatiale de référence : {premiere_spatiale}")

# export spatial
gdf0 = gpd.read_file(gpkg, layer=premiere_spatiale)
gdf0.to_file(export, layer=premiere_spatiale, driver="GPKG")

conn_export = sqlite3.connect(export)

# autres couches
for couche in couches:
    if couche == premiere_spatiale:
        continue

    try:
        gdf = gpd.read_file(gpkg, layer=couche)
    except Exception:
        print(f"lecture impossible : {couche}")
        continue

    if len(gdf) == 0:
        print(f"couche vide : {couche}")
        continue

    if "geometry" in gdf.columns:
        gdf.to_file(export, layer=couche, driver="GPKG")
        print(f"spatial : {couche}")
    else:
        gdf.to_sql(couche, conn_export, if_exists="replace", index=False)
        print(f"non spatial : {couche}")

conn_export.close()
print("Export terminé")
