# Desarrollo del piloto

- Conserva el motor separado de la interfaz y del generador PDF. Ambos consumen los resultados del mismo motor.
- Mantén explícitas las unidades de entrada y salida y el alcance de las memorias para revisión.
- Utiliza datos ficticios en código, pruebas y ejemplos de este repositorio público.
- Verifica cambios con `python -m unittest discover -s tests -v`.
