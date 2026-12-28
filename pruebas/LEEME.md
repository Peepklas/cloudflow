# Pruebas

| Archivo | Qué comprueba |
| --- | --- |
| `../motor/probar.py` | El programa que usa Claude: buscar, guardar, unir cambios, actualizar |
| `iguales.js` | Que la app y ese programa usen las mismas palabras, nombres y búsquedas, que armen el mismo índice general, y que los colores se lean |
| `segura.js` | Que la app no hable con otros sitios ni meta código de afuera |
| `red.js` | Que la forma «Red» ponga cada carpeta en su zona, sin pisarse, en cientos de mapas inventados |
| `probar_app.py` | La app en un navegador: idiomas, persona nueva, notas, el cerebro grande, la app y el motor juntos, copias, versiones, medidas, la forma «Red» y el modelo que basta |

`base-falsa.js` imita la base privada que Claude le da a la app. Todos los datos son inventados: salen de `app/muestras/`. No agregues notas reales, tampoco tuyas.

Con `--fotos`, `probar_app.py` deja una foto de cada pantalla en `pruebas/fotos/`.
