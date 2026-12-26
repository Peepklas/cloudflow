# Licencias de terceros

Cloudflow es de Peepklas y se publica con la [licencia GPL](LICENSE), versión 3 o posterior. Lleva adentro una parte que viene de otro proyecto:

- **`app/cerebros.js`**, las figuras de los cerebros en 3D. Se calcularon a partir de fsaverage5, la superficie de cerebro de FreeSurfer (The General Hospital Corporation, Boston). Son versiones simplificadas, solo para dibujar. Su licencia está completa en [`app/licencia-freesurfer.txt`](app/licencia-freesurfer.txt) y tiene que ir siempre junto a ese archivo. Cloudflow se puede repartir junto con él, como dice [`app/licencia.txt`](app/licencia.txt).

Otras cosas se usan sin estar incluidas:

- **Las letras** se bajan de Google Fonts al abrir la app.
- **acorn, acorn-walk y Playwright** se usan solo para las pruebas y las traducciones.
- **numpy, scipy, nibabel, nilearn, matplotlib y fast-simplification** se usan solo para volver a calcular los cerebros en 3D.
