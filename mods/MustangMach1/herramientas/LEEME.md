# Herramientas del Mustang

Regeneran los archivos de `../datos` a partir del modelo original. No hacen falta para jugar ni para compilar.

1. Descarga el modelo en formato `.glb` desde [Sketchfab](https://sketchfab.com/3d-models/ford-mustang-mach-1-free-model-f16c3daf03e84b49b4075d51767226dd).
2. `pip install numpy opencv-python fast-simplification`
3. `python convertir.py modelo_descargado.glb ../datos/modelo/mustang.obj`
4. `python pintar.py ../datos`

`pintar.py` sobrescribe las decoraciones `1.png` a `7.png` y la máscara de suciedad. Si has editado alguna a mano, guarda una copia antes. Si cambian los ejes que muestra `convertir.py`, hay que copiarlos en `src/Modelo.cs`.
