# Los cerebros en 3D

`app/cerebros.js` sale de aquí. Parte de la superficie `fsaverage5` de FreeSurfer, que viene dentro de `nilearn`, y la convierte en líneas, capas, cortes, triángulos y puntos livianos para dibujar.

No hace falta correr esto para trabajar en la app. Solo si quieres cambiar las figuras:

```
pip install numpy scipy nibabel nilearn matplotlib fast-simplification
cd herramientas/malla
python3 modelo.py      # calcula los pliegues y los guarda en modelo.pkl
python3 exportar.py    # escribe app/cerebros.js
```

La licencia de FreeSurfer está completa en `app/licencia-freesurfer.txt` y tiene que ir siempre junto a `cerebros.js`. Las figuras son para dibujar, no para uso médico.
