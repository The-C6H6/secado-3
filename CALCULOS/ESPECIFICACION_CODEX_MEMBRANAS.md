# Membrane Optimization Lab — Especificación técnica para Codex

**Proyecto:** simulador interactivo de permeación binaria de gases, resolución del ejemplo 14.6 de Seader y optimización de membranas en serie.

**Idioma:** español (México). **Unidades internas:** lbmol/h, ft, ft², psia y lbmol·ft/(ft²·h·psi). **Tipo:** aplicación web científica local, reproducible, sin necesidad de servicios externos.

## 0. Instrucciones de ejecución para Codex

Implementa una aplicación funcional, no un mockup. Lee este archivo completo antes de modificar el repositorio. Inspecciona el código existente; si no existe, inicializa un proyecto Python con `uv`. No sacrifiques exactitud física por estética. Divide el trabajo en modelo y pruebas, resolución, optimización, cascada, interfaz y validación final. Usa la skill **Impeccable** si está instalada (en Codex, `$impeccable` o selección desde `/skills`; consultar la instalación real y sus instrucciones). Si no está disponible, informa de ello y aplica los criterios de diseño de esta especificación; no simules haberla ejecutado ni descargues código sin autorización.

Entrega código ejecutable, `pyproject.toml`, lockfile, `README.md`, `DESIGN.md`, pruebas automatizadas y datos de referencia. Ejecuta `uv run pytest` y realiza una prueba visual de la aplicación. Documenta las decisiones, discrepancias y limitaciones. No alteres los datos de referencia para hacer pasar pruebas. No inventes resultados ni imágenes experimentales.

## 1. Objetivo, alcance y stack

La aplicación debe permitir explicar en clase **por qué** existe un compromiso entre flujo de permeado y pureza, resolver el ejemplo original del libro, modificar condiciones de operación, hallar un óptimo mediante un criterio explícito y simular una cascada de enriquecimiento. La explicación se recalcula con los datos activos. La optimización no es una ecuación del Seader: es una extensión propuesta.

### 1.1 Stack obligatorio y complementario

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

No se necesita FastAPI, React ni base de datos para esta versión. Streamlit se ejecuta localmente y permite presentar desde un navegador. Si se requiere una interfaz web de máxima personalización en una fase posterior, conservar el núcleo Python y considerar React + FastAPI. No incorporar esa complejidad en el MVP.

```bash
uv sync
uv run streamlit run app.py
uv run pytest
```

## 2. Fuente y datos de referencia

### 2.1 Seader, ejemplo 14.6

J. D. Seader, E. J. Henley y D. K. Roper, *Separation Process Principles*, 3.ª edición, capítulo 14, sección 14.3, ejemplo 14.6, **Air Separation by Permeation**, pp. 518–519 (páginas 546–547 del archivo Seader.pdf de la biblioteca del usuario). Enunciado parafraseado: separar aire seco con una membrana compuesta de polietileno de baja densidad, más permeable al O₂. Alimentación 20 000 ft³ estándar/min, a 150 psia y 78 °F; permeado a 15 psia; calcular balances y área en función del corte. Supone mezcla perfecta en ambas cámaras, sin pérdidas de presión ni resistencias externas. Composición binaria aproximada: 21% O₂ y 79% N₂. El espesor original es **0.2 µm**, no 0.02 µm. La temperatura se conserva como dato de referencia; no hay ley de dependencia térmica de permeabilidad en este ejemplo.

| Entrada | Valor | Unidad / nota |
|---|---:|---|
| A | O₂ | componente más permeable |
| B | N₂ | componente menos permeable |
| $z=x_{FA}$ | 0.21 | fracción molar |
| $Q_{F,STP}$ | 20000 | ft³(STP)/min |
| $V_{m,STP}$ | 359 | ft³(STP)/lbmol, redondeo del libro a 0 °C y 1 atm |
| $N_F$ | 3342.6183844 | lbmol/h, sin redondear con 359 |
| $N_F$ (referencia redondeada) | 3343 | lbmol/h |
| $P_F=P_R$ | 150 | psia |
| $P_P$ | 15 | psia |
| $T$ | 78 | °F |
| $l_M$ | 0.2 | µm = 6.561679790×10⁻⁷ ft |
| $P_{M,A}$ | 16.2×10⁻¹² | lbmol·ft/(ft²·h·psia), valor redondeado del libro |
| $P_{M,B}$ | 5.43×10⁻¹² | misma unidad |
| $\bar P_{M,A}$ | 24.55×10⁻⁶ | lbmol/(ft²·h·psia), referencia impresa |
| $\bar P_{M,B}$ | 8.23×10⁻⁶ | misma unidad |
| $\alpha^*_{A,B}$ | 2.98 | valor redondeado para la deducción del libro |

Al convertir desde solubilidad y difusividad, el libro da para N₂ aproximadamente $0.073\times10^{-12}$ cm³(STP)·cm/(cm²·s·Pa). Los apuntes del aula usan $2.2\times10^{-13}$ para O₂ y $0.73\times10^{-13}$ para N₂. Estos últimos son los valores del preset Aula.

### 2.2 Tabla publicada por Seader (fixture inmutable)

| θ | x_RA | y_PA | α_AB | A_M (ft²) |
|---:|---:|---:|---:|---:|
| 0.01 | 0.208 | 0.406 | 2.602 | 22000 |
| 0.20 | 0.174 | 0.353 | 2.587 | 462000 |
| 0.40 | 0.146 | 0.306 | 2.574 | 961000 |
| 0.60 | 0.124 | 0.267 | 2.563 | 1488000 |
| 0.80 | 0.108 | 0.236 | 2.555 | 2035000 |
| 0.99 | 0.095 | 0.211 | 2.548 | 2567000 |

### 2.3 Tabla del pizarrón (fixture independiente, transcripción)

Columnas: θ, y_PA, x_RA, α_AB, N_P (lbmol/h), N_A (lbmol/h), A_M (ft²). No confundir N_A con N_P. La última columna es área, no flujo.

```csv
theta,y_pa,x_ra,alpha_ab,n_p,n_a,area_ft2
0.01,0.4079,0.2080,2.623,33.426,13.63,21779.32
0.10,0.3817,0.1909,2.616,334.26,127.57,223047.07
0.20,0.3544,0.1739,2.608,668.52,236.92,456999.59
0.30,0.3293,0.1589,2.600,1002.786,330.26,700533.61
0.40,0.3066,0.1456,2.594,1337.047,409.89,952231.33
0.50,0.2860,0.1340,2.588,1671.309,477.96,1210871.26
0.60,0.2674,0.1238,2.583,2005.571,536.36,1475240.80
0.70,0.2508,0.1149,2.578,2339.833,586.73,1744520.36
0.80,0.2358,0.1070,2.575,2674.095,630.43,2018855.61
0.90,0.2223,0.0997,2.582,3008.357,668.64,2306127.30
0.99,0.2112,0.0944,2.568,3309.192,698.79,2546887.50
```

La tabla fotografiada tiene redondeos y discrepancias; por ejemplo, a θ=0.9, usando los valores visibles, el balance da x_RA=0.0993 en vez de 0.0997. No corregir el fixture; mostrar diferencia y calcular usando valores propios de precisión completa. Las áreas de la tabla sugieren 0.2 µm; no asumir que un valor ambiguo manuscrito de 0.02 µm es correcto. Ofrecer presets Seader, Aula y Personalizado; las constantes y procedencia de cada uno son visibles. En Seader usar por defecto PM_A y PM_B impresos y el espesor exacto; no imponer además permeancias o selectividad incompatibles. Un modo didáctico separado puede reproducir los redondeos impresos, con aviso.

## 3. Variables, unidades y ecuaciones fundamentales

### 3.1 Nomenclatura

| Símbolo | Variable en Python | Interpretación |
|---|---|---|
| $N_F,N_R,N_P$ | `n_f,n_r,n_p` | flujos molares alimentación, retentado y permeado |
| $N_A,N_B$ | `n_a,n_b` | flujos de los componentes A y B en permeado |
| $x_{FA}=z$ | `z` o `x_fa` | fracción de A en alimentación |
| $x_{RA}=x$ | `x_ra` | fracción de A en retentado |
| $y_{PA}=y$ | `y_pa` | fracción de A en permeado |
| $P_F,P_R,P_P$ | `p_f,p_r,p_p` | presiones absolutas |
| $P_{M,A},P_{M,B}$ | `pm_a,pm_b` | permeabilidades intrínsecas, no permeancias |
| $\bar P_{M,A},\bar P_{M,B}$ | `perm_a,perm_b` | permeancias |
| $l_M$ | `thickness` | espesor de película selectiva |
| $\alpha^*$ | `alpha_star` | selectividad ideal |
| $\alpha$ | `alpha_ab` | factor de separación efectivo |
| $r$ | `r` | relación de presiones |
| $\theta$ | `theta` | corte editable definido por el usuario |
| $\phi$ | `phi` | fracción física total permeada, siempre N_P/N_F |
| $A_M$ | `area` | superficie de membrana |
| $J$ | `objective` | enriquecimiento neto en lbmol/h |

B es el complemento de A en cada corriente: $x_{FB}=1-z$, $x_{RB}=1-x$, $y_{PB}=1-y$.

### 3.2 Conversión obligatoria de permeabilidad (mostrar cada paso)

Unidad base de entrada: cm³(STP)·cm/(cm²·s·Pa).

$$1\ \mathrm{cmHg}=\frac{101325}{76}\ \mathrm{Pa}$$

$$1\ \mathrm{Barrer}=10^{-10}\frac{\mathrm{cm^3(STP)\,cm}}{\mathrm{cm^2\,s\,cmHg}}$$

$$\boxed{P_{M,i}[\mathrm{Barrer}]=P_{M,i}[\mathrm{cm^3(STP)\,cm/(cm^2\,s\,Pa)}]\left(\frac{101325}{76}\right)10^{10}}$$

$$\boxed{P_{M,i}[\mathrm{lbmol\,ft/(ft^2\,h\,psi)}]=P_{M,i}[\mathrm{Barrer}]\,(5.584\times10^{-12})}$$

Ejemplo Aula (sin redondear internamente): A = 2.2e-13 → 2.933092105 Barrer → 1.637839e-11 aproximadamente; B = 0.73e-13 → 0.973253289 Barrer → 5.434646e-12 aproximadamente. Calcular con las constantes, no con números de ejemplo copiados. Factor de Barrer a unidades inglesas es convencional/redondeado; el retorno debe usar su inverso para preservar coherencia. El cociente de permeabilidades se conserva con ambas conversiones.

El formulario debe permitir que PM_A y PM_B se introduzcan en unidades distintas y se conviertan individualmente a la unidad interna. Dropdowns mínimos: unidad de Pa indicada arriba, Barrer, unidad inglesa. Mostrar valor original, conversión, valor intermedio, unidad final y copia en notación científica. Opcional SI mol·m/(m²·s·Pa), solo con STP definido explícitamente y pruebas. Registrar que STP es volumen estándar de gas, no volumen real a P_R. Si se elige GPU, habilitar un modo separado de **permeancia**; nunca tratar GPU como permeabilidad ni dividir por espesor por segunda vez.

Otras conversiones: µm, nm, mm, cm, m, in, ft para espesor; psia, Pa, kPa, bar(a), atm para presión; lbmol/h, mol/s, kmol/h y caudal estándar (con base STP visible) para flujo. No aceptar presiones manométricas sin convertir explícitamente a absolutas con una presión ambiente definida. Nunca usar `psi` diferencial como presión absoluta de alimentación sin confirmación de base.

### 3.3 Selectividad, permeancia y relación de presiones

$$P_{M,i}=H_iD_i\quad\text{(si se proporcionan solubilidad y difusividad compatibles)}$$
$$\boxed{\alpha^*=\frac{P_{M,A}}{P_{M,B}}=\frac{\bar P_{M,A}}{\bar P_{M,B}}}$$
$$\boxed{r=\frac{P_P}{P_R}},\qquad \bar P_{M,i}=\frac{P_{M,i}}{l_M}$$

Para el ejemplo no hay caída de presión: $P_F=P_R=150$ psia y $r=15/150=0.1$. El modo general podrá permitir una presión de retentado explícita con aviso de que usa un modelo de mezcla completa a P_R, no un perfil de pérdida de presión. No calcular r con P_F si P_R difiere.

### 3.4 Balances y transporte

$$N_F=N_R+N_P$$
$$zN_F=xN_R+yN_P$$
$$N_A=yN_P,\qquad N_B=(1-y)N_P$$
$$N_{A,F}=zN_F,\quad N_{A,R}=xN_R,\quad \eta_A=\frac{yN_P}{zN_F}$$
$$\Delta p_A=xP_R-yP_P,\qquad \Delta p_B=(1-x)P_R-(1-y)P_P$$
$$N_A=A_M\bar P_{M,A}\Delta p_A,\qquad N_B=A_M\bar P_{M,B}\Delta p_B$$
$$\boxed{A_M=\frac{N_Py}{\bar P_{M,A}(xP_R-yP_P)}}$$
$$A_{M,B}=\frac{N_P(1-y)}{\bar P_{M,B}[(1-x)P_R-(1-y)P_P]}$$

Comprobar que ambas áreas coinciden dentro de tolerancia; usar discrepancia como diagnóstico. La tabla debe incluir recuperación de A opcional, no confundir con pureza ni corte.

## 4. Módulo I — Calculadora de problemas y solución del sistema 4×4

### 4.1 Entradas y widgets

Selector de preset (Seader / Aula / Personalizado), nombres de componentes, composición z editable (fracción o %), caudal de alimentación y unidad, P_F/P_R/P_P y unidades, T (informativo), espesor y unidad, PM_A/PM_B y unidades independientes, θ inicial, rango θ (por defecto [0.1, 0.9]), incremento (0.1), tolerancia y método de resolución. Opción «Agregar extremos de referencia 0.01 y 0.99», desactivada inicialmente; botón «Rango Seader» usa 0.01, 0.2, 0.4, 0.6, 0.8, 0.99. Si el incremento no divide el intervalo, incluir el extremo de manera explícita, sin duplicados. Limitar puntos por corrida (p. ej. 2000; configurable con máximo duro). Mostrar validación en cada entrada y conservar la última solución válida como histórica, marcada desactualizada si cambia el formulario.

### 4.2 Corte editable y dropdown de variables

Por defecto:

$$\boxed{\theta=\frac{N_P}{N_F}}$$

Implementar `st.text_input` o `st.text_area` para editar el lado derecho o una igualdad completa `theta = n_p / n_f`. Mostrar vista previa LaTeX, dominio y lista de variables detectadas. El dropdown solicitado permite insertar/seleccionar las variables de la fórmula (`n_p`, `n_f`, `n_r`, `n_a`, `n_b`, `x_ra`, `y_pa`, `z`, `alpha_ab`) con descripción; un selector adicional elige preset de ecuación. La incógnita de flujo por defecto es n_p; si se permite escoger n_r, efectuar sustitución equivalente mediante el balance total. No permitir elegir n_f como incógnita mientras es una entrada fija; no confundir insertar símbolo con elegir incógnita del sistema.

Presets: corte total `n_p/n_f`, relación permeado/retentado `n_p/n_r`, recuperación de A `n_a/(z*n_f)`, y personalizada. **Solo el primer preset hace θ=φ.** El rango [0.1,0.9] corresponde al valor de la ecuación elegida; la factibilidad de ese intervalo debe comprobarse. En UI mostrar siempre θ definido y φ=N_P/N_F por separado si no coinciden. La ecuación del balance que emplea θ directamente solo es válida para el corte estándar. Si el usuario redefine el corte, el modelo físico usa φ internamente.

Seguridad: no ejecutar `eval`, `exec`, `sympify`/`parse_expr` directos sobre texto no confiable. Construir AST con `ast.parse(..., mode='eval')` para expresiones y permitir exclusivamente nombres en whitelist, números finitos, `+ - * / **`, signo unario, paréntesis; limitar longitud, profundidad, magnitud de exponentes y tiempo/iteraciones. Separar la igualdad permitida antes del parseo, con único lado izquierdo `theta`. Construir objetos SymPy mediante recorrido controlado. Rechazar atributos, llamadas, índices, importaciones, cadenas y símbolos desconocidos. No aceptar fórmulas constantes o que no dependan de ninguna variable desconocida tras sustitución. Mostrar error para división por cero, degeneración, valores no reales o no finitos. Pruebas de seguridad obligatorias.

### 4.3 Cuatro ecuaciones y cuatro incógnitas

Con θ fijado por el barrido, z, n_f, r, α* conocidos, tomar incógnitas $(x,y,\alpha,\phi)$ o $(x,y,\alpha,N_P)$. Usar φ numéricamente para escalamiento y calcular $N_R=N_F(1-\phi)$, $N_P=N_F\phi$; el balance global ya está incorporado, de modo que **no es una quinta incógnita**.

1. Ecuación de corte personalizada $f_1=\theta-g(N_P,N_F,N_R,N_A,N_B,x,y,z,\alpha)=0$; default $f_1=\theta-\phi=0$.
2. Factor de separación efectivo:

$$\boxed{\alpha=\frac{y(1-x)}{x(1-y)}}$$
$$f_2=\alpha x(1-y)-y(1-x)=0$$

3. Ecuación (7) del ejemplo, generalizada con r:

$$\boxed{\alpha=\alpha^*\frac{x(\alpha-1)+1-r\alpha}{x(\alpha-1)+1-r}}$$
$$f_3=\alpha[x(\alpha-1)+1-r]-\alpha^*[x(\alpha-1)+1-r\alpha]=0$$

4. Balance de A:

$$\boxed{x_{FA}N_F=x_{RA}N_R+y_{PA}N_P}$$
$$f_4=z-x(1-\phi)-y\phi=0$$

En el solver, usar residuos adimensionales, escalar f2 y f3 si α* es muy grande, y comprobar las ecuaciones originales (denominadores no nulos) y los balances/transportes al final. No basta con `success=True`. Mostrar tabla de las cuatro ecuaciones, incógnitas, sustituciones, iteraciones/evaluaciones y residual máximo.

### 4.4 Solución explícita y estable (método recomendado por defecto)

Derivar desde transporte dividiendo las ecuaciones de A y B, para caudales positivos:

$$\frac{y}{1-y}=s\frac{x-ry}{1-x-r(1-y)},\qquad s=\alpha^*$$

Del balance:

$$x=\frac{z-\phi y}{1-\phi}$$

Sea $q=r+(1-r)\phi$; se obtiene:

$$\frac{y}{1-y}=s\frac{z-qy}{1-q-z+qy}$$
$$\boxed{ay^2-by+c=0}$$
$$a=(s-1)q,\quad b=1+(s-1)(z+q),\quad c=sz$$

Raíz física (forma racionalizada para evitar cancelación):

$$\boxed{y(\phi)=\frac{2c}{b+\sqrt{b^2-4ac}}}$$

Cuando a=0, la ecuación es lineal, y=c/b. Para s=1, y=x=z y no hay separación. El MVP restringe s≥1 (A es el componente más permeable); ofrecer intercambio A/B explícito si no se cumple, nunca intercambiar silenciosamente. Para el dominio interior, seleccionar raíces reales, compatibles con balances y fuerzas impulsoras. No usar clipping para ocultar errores; permitir solo corrección de redondeo de magnitud menor a tolerancia y reportarla. Implementar cálculo estable del discriminante para casos extremos o validar mediante `brentq` como respaldo. Para φ próximo a 1, evitar cancelación al calcular x usando la relación equivalente $x=ry+(1-r)y/[s-(s-1)y]$, y comprobar el balance. Obtener α desde la ecuación (2). Calcular flujos y área con sección 3.

Para corte estándar θ=φ, evaluar directamente. Para corte personalizado, resolver la ecuación escalar $g(\phi)-\theta=0$ en el dominio físico, sustituyendo x(φ), y(φ), α(φ) y flujos. Buscar cambios de signo en una malla y resolver con `brentq`, comprobar raíces tangenciales por minimización local del residual cuando proceda, detectar singularidades y múltiples soluciones. No afirmar que una malla finita garantiza encontrar todas las raíces de una expresión arbitraria. Si hay varias soluciones, mostrar ramas y permitir selección; no elegir arbitrariamente. Si no existe raíz física, mostrar la fila como no factible, no sustituir por cero. En optimización por corte personalizado usar φ como variable física y transformar el resultado a θ; tratar la restricción de θ como restricción de factibilidad (posiblemente intervalos disjuntos).

Método adicional «Sistema 4×4»: `scipy.optimize.least_squares` con límites físicos, inicialización desde solución explícita o continuación de la fila anterior, y multisemillas para casos personalizados. Mostrar ecuaciones originales y verificar transporte. Comparar resultados con la solución explícita; si no convergen o difieren, reportar diagnóstico. No convertir una falta de convergencia en un dato válido. Una solución 4×4 no necesita ser el método exclusivo para justificar la matemática.

### 4.5 Tabla y visualización de resultados

Columnas obligatorias (orden semejante al pizarrón): θ, y_PA, x_RA, α_AB, N_P, N_A, A_M. Añadir opcionalmente φ, N_R, N_B, recuperación de A, J, Δp_A/Δp_B, residual y estado. Encabezados con unidades; fracciones con 4–6 decimales, flujos y áreas con precisión de presentación configurable, unidades modificables sin recalcular el modelo físico. Calcular en precisión completa. Separar datos calculados y datos publicados, con tabla de diferencias absolutas y relativas. No ajustar α para que parezca constante; usar el valor efectivo de cada fila, y explicar su variación pequeña en el caso base.

Gráficos obligatorios, todos con θ en X para el corte estándar (y selector de φ para corte personalizado): y_PA y x_RA vs θ; N_P, N_A vs θ; α_AB vs θ y línea α*; A_M vs θ; recuperación de A y pureza vs θ. Para magnitudes de distintas unidades usar paneles separados o dos ejes claramente rotulados; evitar escala engañosa. Hover con unidades, marcadores en tabla y óptimo, descarga CSV/XLSX. Mostrar incertidumbre de redondeo de los datos de aula como nota, no como error experimental medido.

## 5. Módulo II — Optimización explicada paso a paso

### 5.1 Definición física de la función objetivo

Objetivos conflictivos: maximizar N_P favorece mayor corte; maximizar y_PA favorece menor corte para la mezcla enriquecida. No igualar derivadas de distintas unidades ni afirmar que exista un máximo simultáneo individual. Mostrar dos curvas y el frente de compromiso. El criterio elegido para el proyecto es **enriquecimiento neto del permeado con respecto a la alimentación de esa etapa**:

$$\boxed{J(\phi)=N_P(\phi)[y(\phi)-z]=N_F\phi[y(\phi)-z]}$$

En el ejemplo z=0.21, θ=φ:

$$\boxed{J(\theta)=N_P(\theta)[y_{PA}(\theta)-0.21]}$$

La resta de 0.21 es el contenido de A de una corriente de aire sin separar con igual flujo. No es masa creada, ganancia monetaria ni pureza máxima. En una etapa posterior, **sustituir 0.21 por z_i**, su composición real de entrada. Balance equivalente $J=N_R(z-x)$, útil para verificación. Para φ=0 no hay producto; para φ=1 no hay separación; ambos límites dan J=0. J es positiva en el interior cuando s>1, 0≤r<1 y 0<z<1.

### 5.2 Deducción simbólica y derivadas

Presentar secuencia: balance total → corte → flujo → balance de A → cociente de transporte → cuadrática → raíz física → función objetivo → derivadas → máximo. Mostrar ecuaciones generales en LaTeX y sustitución con parámetros activos, no capturas estáticas. SymPy genera las expresiones y `lambdify(..., modules='numpy')` permite evaluar las curvas. La deducción se escribe como pasos con significado, no como una cadena de simplificaciones automáticas opacas.

Con $a(\phi)=(s-1)[r+(1-r)\phi]$, $b=1+(s-1)[z+r+(1-r)\phi]$ y $c=sz$:

$$a'=b'=(s-1)(1-r)$$
$$a'y^2+2ayy'-b'y-by'=0$$
$$\boxed{y'=\frac{a'y(1-y)}{2ay-b}}$$

Para s>1 y raíz física interior, denominador negativo y y'<0. Asimismo:

$$N_P'=N_F$$
$$\boxed{J'=N_F[y-z+\phi y']}$$
$$J'=0\iff y-z+\phi y'=0$$
$$J''=N_F[2y'+\phi y'']$$

Si se desea, mostrar $y''$ obtenido por diferenciación implícita:

$$y''=-\frac{2a(y')^2+(4a'y-2b')y'}{2ay-b}$$

En la deducción con θ estándar, usar θ en lugar de φ. Con θ personalizado, no aplicar la derivada N_P'=N_F respecto de θ; si la rama es diferenciable, aplicar regla de la cadena, y si no, optimizar en φ. Mostrar derivada segunda o evidencia de cambio de signo para clasificar máximo, además de comparación contra fronteras. Para s=1, J=0 para todo corte: indicar ausencia de óptimo único y de separación útil.

### 5.3 Algoritmo numérico y controles

Selector de rango operativo: default [0.1,0.9], opción de dominio extendido interior, rango personalizado. No usar 0 o 1 como puntos ordinarios de operación: solo límites didácticos. Buscar máximo global **dentro del dominio factible evaluado**: evaluar extremos, malla, raíces de J' mediante `brentq`, máximos candidatos usando `minimize_scalar(lambda phi: -J(phi), bounds=(lo,hi), method='bounded')` sobre intervalos pertinentes. Comparar candidatos; para el caso estándar con curva unimodal, la minimización acotada funciona bien. Para expresiones personalizadas/objetivos adicionales, no asegurar globalidad sin justificación. Reportar método, convergencia, tolerancia, residual de derivada si interior y verificación por malla. No redondear el argumento antes de evaluar.

Modos mínimos: (1) enriquecimiento J (predeterminado); (2) máxima pureza con límite mínimo de flujo y corte (opcional pero recomendable para aclarar solicitud); (3) máximo flujo sujeto a pureza mínima (opcional); (4) gráfico de Pareto flujo vs pureza con punto seleccionado. Para otros objetivos, mostrar ecuación, criterio y restricciones. Maximizar N_A sin restricciones da el límite de todo el alimento, no separación. Optimización económica queda como extensión futura, requiere costos, vida útil, compresión y precios; no inventarlos.

### 5.4 Referencia numérica verificada independientemente

Para un benchmark didáctico **explícitamente redondeado**: s=2.98, r=0.1, z=0.21, N_F=3343 lbmol/h, P_R=150 psia, P_P=15 psia; usar permeancia A impresa 24.55e-6 solo para comparar área. Este benchmark aísla el efecto de redondeo, no es el preset de permeabilidades internamente coherentes.

| Resultado | Valor aproximado |
|---|---:|
| θ óptimo de J | 0.43028795 |
| y_PA óptimo de J | 0.29914434 (29.9144%) |
| x_RA | 0.14267171 |
| α_AB | 2.56484708 |
| N_P (lbmol/h) | 1438.45263 |
| N_A (lbmol/h) | 430.30496 |
| J máximo (lbmol/h) | 128.22991 |
| A_M calculada por A (ft²) | 1036308.37 |

La tabla impresa usa aproximaciones: comparar composiciones con tolerancia absoluta de 0.002, α con 0.03 y área con tolerancia relativa de 2% en el preset Seader. El benchmark de θ/J usa tolerancias más exigentes (1e-5 y 1e-3). En el preset Aula las diferencias observadas deben aparecer, no presentarse como igualdad exacta. Con s=2.2/0.73 y r=0.1 el resultado teórico de y en θ=0.01 es ≈0.40754, frente a 0.4079 de la foto; este hecho no invalida el modelo.

### 5.5 Gráficos didácticos secuenciales

1. N_P vs θ: recta; mostrar pendiente y aumento de producción.
2. y_PA vs θ: curva decreciente; explicar pérdida de pureza; indicar z=0.21 con línea horizontal cuando aplica.
3. y_PA−z vs θ: enriquecimiento relativo a composición de referencia.
4. J vs θ: curva del compromiso, extremo izquierdo/derecho, punto operativo óptimo, intervalo factible. Tooltip con θ, J, N_P, y_PA.
5. J' vs θ: línea horizontal cero, raíz y signo antes/después; J'' opcional. Si máximo en frontera, indicar que J'=0 no es requisito en esa frontera.
6. Pareto N_P vs y_PA: punto óptimo de J, operación actual y alternativa de mayor pureza, colorear por θ; sin afirmar que J es el único criterio posible.
7. Sensibilidad: mapa de θ_opt o J_max frente a s y r, con parámetros y rango de corte fijos; ejecución opcional con malla limitada. Marcar región inválida y unidades de barra de colores. Si se calcula un mapa, no simular datos.

Cada gráfico tiene una pregunta científica, título, ejes, unidades, leyenda y explicación derivada del resultado activo. Secciones de explicación plegables para detalle algebraico; narración principal visible. Opción alternar «ver valores / ver ecuaciones» y exportación de resultados.

## 6. Membranas en serie (cascada de enriquecimiento)

### 6.1 Topología e interpretación

Se entiende por serie **permeado → alimentación de la siguiente membrana**, con retentados como corrientes de rechazo independientes, sin recirculación. Cada membrana es una etapa de mezcla perfecta. No confundir con módulos en serie por el lado del retentado, ni con contracorriente de un único módulo. Si el permeado a 15 psia alimenta una etapa a 150 psia, se requiere recompresión; representarla en el diagrama y declarar trabajo/costo no calculado. Se supone recompresión y acondicionamiento sin pérdida molar ni cambio de composición; P_R y P_P son entradas de cada etapa. Permitir reutilizar las mismas condiciones o editar por etapa. Si se desactiva recompresión, P_R de la etapa siguiente debe ser compatible con la presión de salida anterior, y P_P<P_R; en caso contrario marcar imposibilidad. No presentar la cascada como económicamente viable por defecto.

```text
                           rechazo R1 (N_R1, x_R1)
                              ^
F1 (N_F1,z1,P_R1) ---> [ M1 ] ---> P1 (N_P1,y1,P_P1)
                                       |
                               [Recompresion]*
                                       v       rechazo R2
                                     [ M2 ] --------> R2
                                       |
                                  P2 (N_P2,y2)
                                       |
                                      ...
                                       v
                                 PRODUCTO FINAL
* Si se restaura la presion alta de alimentacion.
```

$$z_1=z_0,\quad N_{F,1}=N_{F,0}$$
$$\boxed{z_{i+1}=y_i,\qquad N_{F,i+1}=N_{P,i}=\phi_iN_{F,i}}$$
$$J_i=N_{F,i}\phi_i(y_i-z_i)$$
$$N_{P,k}=N_{F,0}\prod_{i=1}^k\phi_i$$
$$A_{total}=\sum_{i=1}^k A_i$$
$$\eta_{A,global}=\frac{N_{P,k}y_k}{N_{F,0}z_0}$$
$$J_{global}=N_{P,k}(y_k-z_0)$$
$$N_{F,0}=N_{P,k}+\sum_i N_{R,i}$$
$$z_0 N_{F,0}=y_k N_{P,k}+\sum_i x_iN_{R,i}$$

No sumar J_i como si fuera J_global: son métricas respecto a distintas alimentaciones. El criterio predeterminado es optimización local/greedy de J_i; no garantiza máximo global de la cascada, máxima recuperación ni menor número de etapas. Si se desea optimización global, es un modo separado futuro con variables φ_1...φ_k y objetivo global sujeto a pureza, área, caudal y costos.

### 6.2 Modo A: número fijo de membranas

Entrada integer k≥1 (default 3, máximo duro 100). Calcular etapa por etapa utilizando su propio z_i y N_F,i. Selector de estrategia: «Máximo enriquecimiento neto J» (default), «Máxima pureza factible» (usa mínimo corte compatible con flujo mínimo), «Corte manual». El término «punto óptimo de Ypa» del requerimiento se interpreta por defecto como y_PA obtenida en el óptimo de J, no como máximo individual de y_PA. Permitir estrategia alternativa explícita. Si se elige pureza máxima, el producto puede ser muy pequeño; mostrar recuperación.

### 6.3 Modo B: pureza objetivo con while y break de seguridad

Entradas: y_target (fracción o %), mínimo flujo de producto (opcional, default 0 como restricción de usuario, además de umbral numérico), máximo etapas (default 30, máximo duro 100), tolerancia de pureza (default 1e-8), umbral de progreso 1e-9, y estrategia. Permitir cortar por pureza o número fijo. Si la alimentación ya cumple pureza, reportar 0 etapas y producto de alimentación (no permeado). Si el usuario solicita 100% exacto con s finito y mezcla inicialmente binaria, advertir que no es alcanzable en número finito de etapas interiores. Si s=1, no hay enriquecimiento y objetivo superior es imposible. Se debe poder usar `break` con estado de terminación explícito, y no congelar la UI.

```python
# Pseudocódigo: adaptar a tipos y validaciones reales; no es código completo.
stages = []
feed = initial_feed
status = "running"
if feed.z >= target - tol:
    status = "already_met"
while status == "running":
    if len(stages) >= max_stages:
        status = "max_stages_reached"
        break
    if feed.n_f <= numerical_min_flow:
        status = "numerical_flow_limit"
        break
    stage = optimize_stage(feed, config_for_stage(len(stages)), strategy)
    if not stage.valid:
        status = "infeasible_or_solver_failed"
        break
    if stage.n_p < minimum_product_flow:
        status = "minimum_product_flow_unmet"
        break  # etapas posteriores solo reducen el flujo
    stages.append(stage)
    if stage.y_pa >= target - tol:
        status = "target_met"
        break
    if stage.y_pa - feed.z <= min_progress:
        status = "no_progress_under_selected_strategy"
        break
    feed = next_feed_from_permeate(stage)  # incluye política de presión
    # Si presión de etapa siguiente es incompatible, detener con diagnóstico.
```

Mantener los resultados parciales aunque no se alcance el objetivo. Distinguir «objetivo no alcanzado con esta estrategia y restricciones» de imposibilidad física global. Para el modo de etapas fijas, loop `for`, mismos guardas y sin detener por pureza salvo elección del usuario. Mínimo flujo de producto es una restricción del proceso, no un artificio para devolver una pureza engañosa. Comprobar que el flujo sea numéricamente representable y reportar pérdidas/estancamiento. Mostrar etapas calculadas, estado, razón, pureza, caudal y recuperación global; no mostrar éxito por llegar al límite. Opcional: en la última etapa, maximizar flujo sujeto a y≥target para evitar sobrepurificación, mostrando explícitamente que es una estrategia diferente.

### 6.4 Ejemplo de cascada (benchmark redondeado, J local)

s=2.98, r=0.1, z_0=0.21, N_F0=3343, mismas condiciones de presión restauradas en cada etapa; corte en [0.1,0.9]. Resultados aproximados obtenidos por optimización escalar independiente:

| Etapa | φ óptimo | Permeado O₂ (%) | N_P (lbmol/h) |
|---:|---:|---:|---:|
| 1 | 0.43029 | 29.9144 | 1438.46 |
| 2 | 0.44985 | 40.8192 | 647.09 |
| 3 | 0.47488 | 52.8818 | 307.29 |
| 4 | 0.50378 | 64.7682 | 154.81 |
| 5 | 0.53328 | 75.1745 | 82.56 |
| 6 | 0.55981 | 83.3590 | 46.22 |

Un objetivo de 80% se alcanza en 6 etapas con esta estrategia, **no necesariamente con el menor número posible**. La pérdida de flujo es considerable. Usar valores completos internos; el fixture se compara con tolerancia (pureza absoluta 5e-5, caudal relativo 1e-3). Mostrar por etapa n_f, z, θ, φ, x, y, α, J, n_p, n_r, n_a, área, presión/recompresión y residual. Gráficos: pureza por etapa con línea de objetivo, flujo por etapa (log opcional), recuperación acumulada y área total. Diagrama Sankey de balance de flujo total o A, con selector y leyenda; nunca mezclar ambas bases en un mismo Sankey.

## 7. Interfaz — Impeccable, informe científico interactivo

### 7.1 Dirección visual

Crear una aplicación de laboratorio con aspecto editorial técnico, no una colección de tarjetas idénticas. Escribir `DESIGN.md` con audiencia (estudiantes/docente de ingeniería química), objetivos, sistema tipográfico, tokens de color, spacing, estados y gráficas. Invocar Impeccable para diseñar/revisar la interfaz y corregir problemas detectados, dentro de las limitaciones reales de Streamlit. No forzar CSS dependiente de clases internas generadas; usar temas y componentes soportados, HTML/SVG local únicamente si necesario y accesible. Estética: fondo claro neutro, texto oscuro, acento azul petróleo o teal, contraste AA, colores diferenciados de A/B y marcadores además de color. Tipografía legible, números tabulares cuando posible, jerarquía clara, whitespace, tablas compactas y títulos editoriales. Tema oscuro opcional, consistente si se implementa. No usar animaciones excesivas, degradados decorativos ni fondos con ruido. Mostrar unidades en todas las cifras; no ocultar supuestos en tooltips como única fuente. Ancho adaptable a laptop/proyector, sidebar colapsable; en móvil apilar paneles sin recortar ecuaciones.

No se requieren imágenes generadas: las visualizaciones con Plotly, diagramas vectoriales y wireframes son más precisas para este sistema. Si se añade una ilustración conceptual, etiquetarla como esquema, no evidencia física ni captura de una app ya implementada. Mantener todas las relaciones de flujo como gráficos calculados, no imágenes estáticas.

### 7.2 Navegación (dos módulos principales)

- **Resolución 14.6**: pestañas Resumen, Datos y ecuaciones, Tabla y gráficas, Validación.
- **Optimización**: pestañas Deducción, Punto óptimo, Sensibilidad/Pareto, Membranas en serie.
- Barra global: preset activo, estado del cálculo, restaurar ejemplo, exportación.
- Estado de sesión compartido: aplicar parámetros de Resolución a Optimización sin reintroducir datos; botón «Usar óptimo en calculadora». No ejecutar optimizaciones complejas en cada keystroke; formularios para cambios costosos, slider interactivo para exploración ligera.

### 7.3 Wireframe ASCII — Resolución

```text
+--------------------------------------------------------------------------------------+
| MEMBRANE OPTIMIZATION LAB     Seader 14.6       [Preset: Seader v] [Exportar v]        |
+-----------------------+--------------------------------------------------------------+
| RESOLUCION 14.6       | 01 / Separacion de aire por permeacion                       |
| > Resumen             | Enunciado | Datos y ecuaciones | Tabla | Validacion          |
|   Datos y ecuaciones  |                                                              |
|   Tabla / validacion  | F ----> [ Membrana ] ----> R                                  |
|                       |                | P                                           |
| OPTIMIZACION          |   NF: ...      r: ...       Alfa ideal: ...                  |
|   Deduccion           |                                                              |
|   Punto optimo        | 02 / Parametros de operacion                                 |
|   Sensibilidad        | [A: O2] [B: N2] [z: .21]       [Caudal] [unidad v]           |
|   Membranas en serie  | [PR: 150] [PP: 15] [unidad v] [espesor: .2] [um v]           |
|                       | [PM_A: ...] [Barrer v]  [PM_B: ...] [Pa-base v]               |
| [Restaurar ejemplo]   | [Ver conversion paso a paso]                                |
|                       | 03 / Ecuacion de corte                                       |
|                       | theta = [ n_p / n_f                  ] [Variables v]        |
|                       | LaTeX: theta = Np/Nf  | Rango [0.1] [0.9] Paso [0.1]        |
|                       | [x] Mostrar 4x4 [Metodo v] [Resolver problema]              |
|                       | 04 / Resultados                                              |
|                       | theta | yPA | xRA | alfa | Np | NA | Area | Estado           |
|                       | 0.1   | ... | ... | ...  | ...| ...| ...  | OK              |
|                       | [Curvas de composicion] [Curvas de flujo]                    |
|                       | [Area y selectividad]  [Comparar con el libro]              |
+-----------------------+--------------------------------------------------------------+
```

### 7.4 Wireframe ASCII — Optimización como informe

```text
+--------------------------------------------------------------------------------------+
| OPTIMIZACION / Enriquecimiento neto           [Datos: Seader] [Aplicar cambios]       |
+--------------------------------------------------------------------------------------+
| Pregunta: Que corte maximiza el enriquecimiento, sin perder todo el flujo?            |
|                                                                                      |
| 1. Balance de materia    [LaTeX + sustitucion con datos activos]                      |
| 2. Conflicto de objetivos                                                           |
|    +----------------------------------+ +-----------------------------------------+ |
|    | Np vs theta       /               | | yPA vs theta     \                      | |
|    |                 /                 | |                    \__                  | |
|    +----------------------------------+ +-----------------------------------------+ |
| 3. Funcion objetivo  J = NF theta (yPA - z) [Por que restar z?]                       |
| 4. Derivacion         [Ver algebra detallada] [J' = 0] [J'' / fronteras]             |
|    +----------------------------------------------------------------------------+   |
|    | J vs theta            .--*--.            * optimo / o punto actual          |   |
|    |                    .-'   |   '-.                                            |   |
|    +----------------------------------------------------------------------------+   |
|  theta opt = ...  | pureza = ... % | Np = ... lbmol/h | J = ... lbmol/h             |
|  [Slider theta de exploracion]   [Ir al optimo]   [Ver Pareto / sensibilidad]       |
|  Interpretacion, supuestos, residual y comparacion contra extremos                   |
+--------------------------------------------------------------------------------------+
```

### 7.5 Wireframe ASCII — Cascada

```text
+--------------------------------------------------------------------------------------+
| MEMBRANAS EN SERIE / Cascada de enriquecimiento                                     |
| Estrategia [Max J local v]  Modo (o) Numero fijo  ( ) Pureza objetivo                 |
| [Etapas: 3]   [Pureza meta: 80%]   [Max etapas: 30]  [Flujo min: ...]                 |
| [x] Recompresion entre etapas    [Mismas condiciones v]      [Simular]                |
+--------------------------------------------------------------------------------------+
| F ---> [M1] ---> [C] ---> [M2] ---> [C] ---> [M3] ---> Producto                       |
|          |                 |                 |                                      |
|          R1                R2                R3                                     |
| Estado: objetivo cumplido / limite / flujo insuficiente / no factible                |
| Etapa | z entrada | theta | y salida | Np | NR | recuperacion | Area | J              |
| [Pureza por etapa + linea de meta]        [Flujo por etapa / escala log]             |
| [Sankey calculado]                       [Area y recuperacion global]              |
| [Ver calculo detallado de etapa v]        [Exportar cascada]                         |
+--------------------------------------------------------------------------------------+
```

Los wireframes son guías de jerarquía, no plantillas de píxeles. Impeccable puede ajustar diseño sin alterar datos, fórmulas ni campos mínimos. Realizar revisión visual en escritorio y pantalla estrecha; no exigir un framework frontend adicional solo por estética.

## 8. Arquitectura y contratos de código

```text
membrane-optimization/
  app.py
  pyproject.toml
  uv.lock
  README.md
  DESIGN.md
  .streamlit/config.toml
  core/
    __init__.py
    models.py          # dataclasses / enums / validacion
    units.py           # conversiones y constantes STP
    cut_expression.py  # AST whitelist y ecuaciones
    membrane.py       # solucion cerrada, balances, transporte, area
    solver.py         # residual 4x4, busqueda escalar, ramas
    equations.py      # expresiones simbolicas y LaTeX
    optimization.py   # objetivos, derivadas, candidatos y maximos
    cascade.py        # etapas, guardas, balances globales
    presets.py        # datos de entrada y procedencia
  ui/
    resolution.py
    optimization.py
    cascade.py
    components.py
    plots.py
    exports.py
  data/
    seader_reference.csv
    classroom_reference.csv
  tests/
    test_units.py
    test_membrane.py
    test_cut_expression.py
    test_solver.py
    test_optimization.py
    test_cascade.py
    test_presets.py
    test_app.py       # Streamlit AppTest si es compatible
```

No mezclar lógica de Streamlit con cálculo puro. `core` no importa `streamlit` ni `plotly`. Tipos sugeridos `Feed(z,n_f,p_f,p_r,p_p,temperature)`, `Membrane(pm_a,pm_b,thickness)`, `CutSpec(expression,domain)`, `SolverConfig`, `StageResult`, `OptimizationResult`, `CascadeResult`. Usar dataclasses congeladas o modelos validados, estados explícitos y mensajes descriptivos. API orientativa:

```python
convert_permeability(value, source_unit, target_unit) -> float
solve_at_phi(feed, membrane, phi) -> StageResult
solve_at_theta(feed, membrane, cut_spec, theta) -> list[StageResult]
solve_4x4(feed, membrane, cut_spec, theta, initial_guess) -> list[StageResult]
sweep(feed, membrane, cut_spec, theta_values) -> list[StageResult]
optimize_stage(feed, membrane, cut_spec, config, strategy) -> OptimizationResult
simulate_cascade(initial_feed, stage_configs, cascade_config) -> CascadeResult
```

Listas de soluciones permiten múltiples ramas; no retornar una fila sin estado para un caso fallido. Usar constantes de conversión centralizadas, no duplicar en UI. Cachear funciones puras costosas/expresiones simbólicas con entradas hashables; evitar mutar objetos cacheados entre sesiones. Mantener parámetros y resultados por sesión. No almacenar credenciales ni requerir internet. Exportar con identificador de corrida, versión del modelo, parámetros, unidades, criterio, estado y residuos. XLSX: hojas entradas, resultados, optimización, cascada y validación (cuando existan); CSV por tabla. PDF es opcional posterior, no condiciona la entrega. Evitar inyección de fórmulas en exportaciones de texto personalizado (escapar prefijos de fórmula cuando corresponda).

## 9. Validaciones, restricciones y casos límite

- Entradas reales finitas; N_F>0, l_M>0, PM_A>0, PM_B>0, 0<z<1, 0≤P_P<P_R, P_R>0. P_P=0 es un límite matemático idealizado, advertir. s≥1 por convención de componente A. No admitir permeabilidad cero en MVP; explicar que es un caso especial de rechazo perfecto fuera de alcance.
- Operaciones interiores: 0<φ<1, 0<x,y<1; α positivo, Δp_A>0 y Δp_B>0 para modelo de transporte hacia permeado; área finita y positiva. Para s>1 verificar x<z<y con tolerancia. Si no se cumple, informar.
- En φ=0 no existe caudal de producto; y es un límite de pureza, no producto disponible. En φ=1, N_R=0 y composición x es límite, no una corriente existente; no dividir por 1−φ. Dibujar límites teóricos separados de operación calculable; no evaluar el balance singular directamente. No afirmar área infinita por defecto: verificar límite/modelo si se desea.
- Validar N_R+N_P=N_F; balance de A y B, área A vs B, las cuatro ecuaciones y relaciones de presión. Tolerancias ejemplo: residual adimensional ≤1e-8, balance molar con atol=1e-8 y rtol=1e-8, área con rtol=1e-7 para parámetros coherentes. Para diagnóstico del benchmark redondeado, no aplicar comparación de área A/B con constantes deliberadamente inconsistentes como criterio de fallo físico del preset normal.
- Si r→1, fuerzas impulsoras pequeñas y problemas de acondicionamiento; detectar y advertir, no producir resultados sin verificación. s→1, sin separación y función plana. Si z→0 o 1, advertir límite; excluir extremos puros en MVP. Valores inválidos deben detener el cálculo con mensajes específicos en español.
- Temperatura no altera automáticamente PM; se requeriría un modelo adicional (por ejemplo Arrhenius validado) con parámetros experimentales. No prometer solución para cualquier mezcla o membrana real; es modelo binario de gases, mezcla completa, permeabilidades constantes e idealización de presión. No usarlo como diseño industrial final sin validación adicional.

## 10. Pruebas y criterios de aceptación

1. **Unidades:** comprobar factor Pa→Barrer y Barrer→unidad inglesa, inversas, ratio PM_A/PM_B, espesor, caudal estándar y presión absoluta. Mezclar unidades A/B y obtener mismo resultado.
2. **Datos:** fixtures de libro/aula separados; presets restaurables; no modificar imágenes/datos de referencia.
3. **Solución estándar:** reproducir benchmark de sección 5.4, balance exacto dentro de tolerancia, monotonía N_P creciente y y decreciente en caso base, α variable, área consistente. Usar malla [0.1,0.9] con nueve filas; activar 0.01/0.99 y preset Seader. Comparar con tabla impresa usando tolerancias indicadas.
4. **4×4:** solución cerrada y solver 4×4 coinciden en puntos de malla, con residual y área verificados; probar configuración modificada de z, s, r y N_F. Cambiar N_F escala flujos/área/J pero no y ni θ_opt en modelo estándar; cambiar espesor escala área pero no composición para corte impuesto.
5. **Corte personalizado:** `n_p/n_f` recupera solución original; `n_p/n_r` con θ=0.5 da φ=1/3; recuperación de A mantiene el balance; expresión constante, rango sin raíz, división por cero y múltiples raíces reciben manejo explícito. Ejemplo de ramas: `4*(n_p/n_f)*(1-n_p/n_f)` con θ=0.75 tiene φ=0.25 y 0.75. Rechazar `__import__`, atributos, llamadas y exponentes abusivos. Verificar que se muestran θ y φ por separado.
6. **Optimización:** comparar J' simbólica con diferencias finitas centradas; verificar J'=0 en óptimo interior y J''<0 en caso base, comparar con fronteras/malla. Caso s=1 no tiene óptimo único; rango [0.6,0.9] encuentra frontera inferior para J en caso base; no confundir máximo de J con máximo de y.
7. **Cascada:** reproducir seis etapas del benchmark; con meta 80% y límite suficiente reportar objetivo alcanzado en 6 (estrategia y condiciones de referencia); con límite 2 reportar no alcanzado; con objetivo ≤z0 reportar 0 etapas; con s=1 detectar falta de progreso; con caudal mínimo alto detener correctamente; con presión incompatible y sin recompresión detener. Verificar balances globales y suma de áreas; probar que cambia z en cada etapa y no usa 0.21 fijo.
8. **UI:** editar PM_A/PM_B en distintas unidades, θ y variables, resolver y modificar valores sin reiniciar; comprobar que los resultados no están hardcodeados. Cambiar pestaña conserva parámetros; errores visibles; gráficos etiquetados y valores de tabla coherentes; exportación legible. Verificar al menos 1280×720 y una vista estrecha. No hay requerimiento de exactitud pixel-perfect del wireframe.
9. **Reproducibilidad:** `uv sync`, ejecución y tests en entorno limpio. Documentar comandos y resultados reales; no afirmar aprobación de pruebas no ejecutadas.

## 11. Contradicciones y decisiones adoptadas (mostrar en informe de alcance)

| Solicitud / posible contradicción | Resolución explícita |
|---|---|
| θ editable y a la vez usar θ=N_P/N_F para todos los balances | Separar θ (definición de usuario) de φ (corte físico). El balance usa φ. |
| 4 ecuaciones pero aparecen N_F, N_P, N_R además de x, y, α y θ | Fijar θ y N_F; eliminar N_R por balance total; incógnitas x,y,α,φ. |
| «Punto óptimo de Ypa» y función J | Default es y_PA en máximo de J, no máxima pureza. Estrategia alternativa con restricción de flujo. |
| Restar 0.21 para todas las etapas | 0.21 corresponde solo al alimento original; usar z_i local. J_global se reporta por separado. |
| Optimizar cada membrana y llamar al sistema óptimo | Optimización local no garantiza óptimo global, mínimo número de etapas ni rentabilidad. Etiquetar correctamente. |
| Permeado en serie a presión menor que alimentación siguiente | Mostrar recompresión o presiones compatibles; no asumir transporte contra gradiente. |
| Rango [0.1,0.9] vs imágenes con 0.01 y 0.99 | Malla default solicitada; añadir extremos opcionales y preset de referencia. |
| PM_A, PM_B y α* editables como datos independientes | PM y espesor son entradas, α* y permeancias son calculados. Si hay modo benchmark redondeado, señalarlo como tal. |
| 0.02 µm ambiguo en apuntes vs 0.2 µm impreso | Usar 0.2 µm por defecto; 0.02 µm es escenario editable, reduce área por factor 10 manteniendo corte y resto constantes. |
| Tabla Seader y foto no exactamente iguales | Presets separados, reporte de diferencia y tolerancias; nunca alterar valores para ajustar. |
| «Cualquier valor» y mezcla real | Solo entradas físicamente válidas bajo modelo binario y supuestos; no extrapolar arbitrariamente. |
| Temperatura editable | Informativa salvo que el usuario aporte una correlación térmica válida. |
| Meta de pureza sin límite de etapas o caudal | While acotado, guardas, progreso y estados; no afirmar que pureza alta sea viable económicamente. |

## 12. Entrega por fases

P0: núcleo científico, unidades, presets, pruebas de referencia, README. P1: UI resolución, ecuación de corte editable y solver 4×4, tablas y curvas. P2: informe de optimización con derivación, gráfica J y J', Pareto, sensibilidad opcional. P3: serie fija/meta, guardas, Sankey, comprobaciones globales, exportación. P4: revisión Impeccable, accesibilidad, pruebas, documentación y limpieza. Completar P0–P3 antes de mejoras ornamentales. Si algo no se completa, identificarlo como pendiente y no sustituirlo por una simulación falsa.

## 13. Referencias de implementación

- Seader, J. D., Henley, E. J., & Roper, D. K. (3.ª ed.). *Separation Process Principles*. Cap. 14, ejemplo 14.6, pp. 518–519. Fuente de ecuaciones y tabla original: archivo Seader.pdf del usuario.
- Fotografías de la clase proporcionadas por el usuario: datos de tabla Aula y apuntes de factores de conversión. La transcripción se conserva como referencia, no como medición independiente validada.
- Streamlit, navegación multipágina: https://docs.streamlit.io/develop/concepts/multipage-apps/overview
- Streamlit, formularios: https://docs.streamlit.io/develop/concepts/architecture/forms
- Streamlit, Plotly: https://docs.streamlit.io/develop/api-reference/charts/st.plotly_chart
- SciPy, optimización y raíces: https://docs.scipy.org/doc/scipy/reference/optimize.html
- SymPy: https://docs.sympy.org/
- Plotly Python: https://plotly.com/python/
- Impeccable: https://github.com/pbakaus/impeccable y https://impeccable.style/

**Definición de terminado:** una aplicación que calcula y explica el proceso usando parámetros reales editables, reproduce razonablemente las referencias publicadas, permite inspeccionar las ecuaciones y sus residuos, encuentra un óptimo verificable bajo un criterio explícito y simula etapas en serie con balances, límites y advertencias correctos. La demostración debe funcionar sin que el presentador tenga que modificar el código.
