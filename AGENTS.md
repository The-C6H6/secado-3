# Permeación de Gases

Calculador de problemas de ingeniería química enfocadas a procesos de separación por membrana y los que involucran una fase sólida. Usando unicamente lenguaje de programación python y usando streamlit en modo Web. Problemas de Permeación de Gases.

## Stack

| Tecnología | Responsabilidad |
|---|---|
| Python + uv | Entorno, dependencias y ejecución reproducible |
| Streamlit | Navegación, formularios, campos, estado de sesión, tablas, informes explicativos y LaTeX |
| Plotly | Gráficos interactivos, curvas, mapa de sensibilidad, flujos de etapas, exportación interactiva HTML opcional |
| SymPy | Expresiones simbólicas, derivadas, despejes, LaTeX y `lambdify` |
| SciPy | `brentq`, `minimize_scalar`, `least_squares` para raíces, optimización y comprobación del sistema 4×4 |
| NumPy | Evaluación vectorizada, mallas y tolerancias numéricas |
| Pint | Dimensiones físicas y conversiones de unidades; constantes STP explícitas para gas estándar |
| Pandas + openpyxl | Tablas, CSV y Excel con datos, unidades, parámetros y resultados |
| pytest | Pruebas de balances, ecuaciones, unidades, optimización y cascadas |

## Módulos de calculo

Para cambios de unidades @./CALCULOS/ESPECIFICACION_CODEX_MEMBRANAS.md

## Manejo de errores

La aplicación debe manejar errores o excepciones en casos de uso de letras en campos numéricos, numeros negativos errores de división entre 0.
