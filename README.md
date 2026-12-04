# Membrane Optimization Lab

Aplicación local en Python/Streamlit para permeación binaria de gases, el ejemplo 14.6 de Seader, optimización de enriquecimiento neto y cascadas alimentadas por permeado. Documento principal: [especificación](CALCULOS/ESPECIFICACION_CODEX_MEMBRANAS.md).

## Ejecutar

Requiere Python 3.11 o posterior y `uv`. Las dependencias están fijadas en `uv.lock`.

```powershell
uv sync --locked
uv run streamlit run app.py
uv run pytest
```

Si el puerto 8501 está ocupado:

```powershell
uv run streamlit run app.py --server.port 8527 --server.address 127.0.0.1
```

No requiere `.env`, credenciales, base de datos ni servicios externos. La primera sincronización puede necesitar internet para descargar paquetes; la aplicación funciona localmente después.

## Uso

1. La aplicación inicia exclusivamente con los valores de **Aula**. El botón **Restaurar valores de Aula** recupera esos datos; no hay selector de presets. Los campos siguen siendo editables y los cambios aplicados se identifican como **Aula · valores modificados**.
2. En **Datos y ecuaciones**, introduce composición, caudal, presiones absolutas, espesor y permeabilidades. A y B admiten unidades independientes. Expande la conversión para ver los pasos y copiar notación científica.
3. Define el corte, rango e incremento; pulsa **Resolver problema**. **Rango Seader** calcula los seis puntos publicados. Los extremos 0.01/0.99 son opcionales en la malla normal.
4. Consulta el punto operativo en **Resumen**, las cuatro ecuaciones y sus residuos, las ramas, las tablas y las gráficas. Cambiar de módulo conserva las entradas. Una entrada inválida conserva el último resultado, marcado histórico.
   El informe **Resolución del sistema de ecuaciones** permite inspeccionar cada fila y el óptimo vigente: ecuaciones físicas, sustituciones dinámicas, balances, flujos y área por ambos componentes. Los residuos escalados, tolerancias y restricciones se encuentran en **Diagnóstico del solucionador numérico**.
5. **Optimización** usa los parámetros ya aplicados. Selecciona criterio y restricciones y pulsa **Calcular óptimo**. La deducción y las curvas se calculan con los parámetros activos. **Usar óptimo en calculadora** actualiza el punto operativo.
   **Deducción** explica paso a paso balances, transporte, cuadrática, raíces, enriquecimiento neto y derivadas, con un ejemplo interactivo de corrientes a igual caudal. **Punto óptimo** muestra sustituciones numéricas, comparación de raíces, curvas de J/J′/J″, producción, referencia y superficie, y el diagnóstico de candidatos y fronteras. Para cortes personalizados, las derivadas se toman respecto a φ y las restricciones siguen expresadas en θ.
6. En **Membranas en serie**, elige etapas fijas o pureza objetivo, estrategia, flujo mínimo y recompresión. Las condiciones por etapa son editables. Los resultados parciales y la razón de terminación permanecen visibles.
7. Descarga CSV o Excel. Excel incluye entradas y las tablas disponibles de resultados, optimización y cascada. Las tablas permiten cambiar precisión y unidades de presentación sin alterar el modelo.

Los campos numéricos de resolución aceptan notación científica y punto decimal. Los errores de letras, valores no finitos, negativos y divisiones por cero producen mensajes en español.

## Arquitectura

- `core/models.py`, `units.py`, `presets.py`: contratos validados, Pint, constantes STP y procedencia.
- `core/membrane.py`: raíz racionalizada, composiciones estables, balances, transporte y áreas independientes A/B.
- `core/cut_expression.py`: AST acotado, whitelist y restricciones de denominadores conservadas antes de simplificar.
- `core/solver.py`: barrido, raíces por cambios de signo/tangencias, ramas y contraste 4×4 con `least_squares`.
- `core/equations.py`, `optimization.py`: SymPy, derivadas, `lambdify`, candidatos y comparación de fronteras/malla.
- `core/cascade.py`: etapas, política de presión, criterios de terminación y balances globales.
- `ui/`: controles, narración, Plotly y exportaciones; no contiene el modelo físico.
- `data/`: tablas publicadas inmutables, separadas de resultados calculados.

## Modelo y decisiones

Unidades internas: lbmol/h, ft, ft² y psia. STP usa 359 ft³/lbmol, a 0 °C y 1 atm según el redondeo del libro. La conversión convencional Barrer → inglesa usa 5.584e-12 y el retorno usa su inverso. El espesor de referencia es **0.2 µm**.

La solución explícita es el método principal por estabilidad; el sistema 4×4 sirve de comprobación independiente, con semillas de cada rama encontrada. Se verifican residuos, balances, fuerzas impulsoras y áreas; `success=True` no basta. La búsqueda personalizada evalúa 401 puntos y raíces con iteraciones acotadas; una malla finita no demuestra exhaustividad para expresiones arbitrarias. Se conservan singularidades incluso si SymPy cancela factores.

θ representa la ecuación editable; φ siempre es NP/NF. Solo el corte estándar permite θ=φ. La optimización usa φ y restringe θ cuando procede. La función J=NP(y−z) mide enriquecimiento neto respecto a la alimentación local, no beneficios económicos ni máxima pureza.

La cascada conecta permeado con alimentación siguiente. Cada etapa actualiza z y NF. Recompresión no altera composición ni caudal, pero su trabajo/costo no se calcula. Sin ella se rechazan presiones incompatibles. Maximizar J por etapa es una estrategia local, no una garantía de óptimo global o mínimo número de etapas.

PP=0 es un límite idealizado. φ=0/1 son límites didácticos, no dos corrientes operables. Con s=1 no hay separación ni óptimo único de J. Temperatura es informativa. No se permiten componentes puros, permeabilidad nula, presiones manométricas implícitas ni inversión silenciosa A/B. Si PM_A<PM_B, el usuario debe intercambiar explícitamente componentes y composiciones.

## Referencias y validación

La interfaz utiliza Aula como única base. Seader y el benchmark se conservan internamente para las pruebas científicas y la comparación bibliográfica, sin ofrecerlos como configuraciones seleccionables. La referencia Seader deriva α* y permeancias de PM_A=16.2e-12, PM_B=5.43e-12 y espesor exacto. No impone además α*=2.98 ni permeancias redondeadas incompatibles. Por eso su óptimo difiere ligeramente del benchmark.

Benchmark separado: s=2.98, NF=3343, r=0.1, z=0.21 y permeancia A=24.55e-6; B se deriva de s para conservar transporte consistente. Las pruebas comprueban θ≈0.43028795, y≈0.29914434, J≈128.22991 lbmol/h y área≈1036308.37 ft². La cascada alcanza 80% en seis etapas, aproximadamente 83.359% y 46.215 lbmol/h.

Tolerancias contra la tabla impresa: composición absoluta 0.002, α absoluta 0.03, área relativa 2%. Residuos físicos ≤1e-8, áreas A/B dentro de 1e-7 relativo. Aula conserva las discrepancias transcritas: no se ajustan datos para hacer pasar pruebas.

Validación ejecutada: 67 pruebas de núcleo, seguridad del parser, raíces múltiples y tangenciales, derivadas frente a diferencias finitas, 4×4 con semillas perturbadas, cascadas, exportación segura y Streamlit AppTest. Revisión de navegador en 1280×720 y 390×844; se verificaron resolución, optimización y cascada. Impeccable: detector sin hallazgos mecánicos; inspección visual corrigió truncamiento de indicadores. Capturas locales en `artifacts/` (no versionadas). El informe detallado está en [docs/VALIDATION.md](docs/VALIDATION.md).

## Alcance

P0–P3 implementados y P4 verificado. Sensibilidad 6×6 y dos criterios alternativos están disponibles. GPU, dependencia térmica, costos de compresión, optimización global de cascada, exportación PDF y tratamiento de mezclas reales quedan fuera de esta versión, conforme a las extensiones opcionales del documento. El cálculo es educativo y requiere validación adicional antes de diseño industrial.

# secado-3
