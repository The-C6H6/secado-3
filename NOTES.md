# Contexto persistente

- Excel: `ui/excel_model.py` genera fórmulas nativas para composiciones, balances, recuperación y área; `ui/table_schema.py` comparte columnas/unidades con las tablas Streamlit. Las entradas numéricas son editables; la cascada enlaza el permeado previo. Los cortes optimizados/personalizados y el número de etapas permanecen importados (Excel no reoptimiza). Cuatro gráficos XY de cascada enlazados a resultados, incluida la referencia de pureza. Hojas auxiliares de cálculo ocultas, sin columnas adicionales en los resúmenes. Verificado con recálculo real en Microsoft Excel cambiando caudal y presión.

- Por petición del usuario, no presentar Δp_A/Δp_B como cálculos, columnas o exportaciones. El desarrollo de área sustituye directamente las composiciones y presiones; el núcleo conserva sus verificaciones físicas internas.

- Optimización didáctica: `ui/optimization_theory.py` desarrolla balances/transporte, cuadrática, selección de raíz, J y derivadas; `ui/optimization_results.py` muestra sustituciones y gráficas. `core/optimization_report.py` obtiene coeficientes y derivadas del modelo SymPy compartido y comprueba raíces. Caso convencional usa θ; personalizados usan φ y restricciones sobre θ, sin prometer inversa ni exhaustividad. Se mantienen sensibilidad y cascadas.

- Informe didáctico 4×4 en `ui/procedure.py`; ecuaciones físicas y comprobaciones en `core/procedure.py`, nomenclatura central en `core/notation.py`. Inspecciona punto activo, filas (incluidas ramas/no factibles) y óptimo vigente. Usa θ solo para el corte convencional y φ para otros cortes; conserva el motor científico. Diagnóstico residual secundario con comprobación de denominadores originales.

- Formulario de operación ordenado en Alimentación, Presiones y Membrana. Cada magnitud y su unidad comparten fila; PF/PR/PP comparten un selector previo. Se conservan las claves de estado al reorganizar controles.

- Se retiró la pestaña Validación y su hoja del informe Excel por petición del usuario. Se mantienen las comprobaciones físicas internas y las pruebas científicas automatizadas.

- Cambio solicitado: la interfaz solo carga/restaura Aula; se eliminó el selector Seader/Aula/Personalizado/Benchmark. Los campos siguen editables y se etiqueta «Aula · valores modificados». Seader y benchmark permanecen internos para pruebas/referencias científicas, no como opciones de configuración.

- Documento principal: `CALCULOS/ESPECIFICACION_CODEX_MEMBRANAS.md`, leído íntegramente. Stack autorizado por el usuario; no añadir dependencias nuevas sin consultar.
- Aplicación Streamlit `app.py`; núcleo puro en `core/`, UI en `ui/`. Ejecutar `uv sync --locked`, `uv run pytest`, `uv run streamlit run app.py`. Alternativa de puerto local: 8527.
- Rama creada: `feat/membrane-lab`. El proyecto inicialmente no tenía Git ni código. El entorno puede dar diferencia de propietario; usar excepción de confianza limitada al comando, `git -c safe.directory='C:/dev/SECADO 3' ...`, sin cambiar configuración global.
- Seader coherente: PM impresas y 0.2 µm; benchmark redondeado separado s=2.98, NF=3343. Fixtures originales libro/aula inmutables. Nunca sustituir cálculos por referencias.
- θ editable no equivale siempre a φ=NP/NF. Conservar singularidades del AST antes de simplificar; no inferir constancia a partir de unas pocas muestras. Seguridad cubre exponentes acumulados y expresiones abusivas.
- Optimización local J=NP(y−zi); cascada actualiza zi/NFi y verifica balances globales. 100% exacto no se satisface mediante una tolerancia de pureza.
- Streamlit elimina estado de widgets no renderizados: se preservan explícitamente las entradas al navegar. Resultados inválidos anteriores deben marcarse históricos y exportar restricciones reales.
- Diseño guiado por Impeccable y sección 7: tema local claro, acento petróleo, controles nativos, columnas adaptables y unidades visibles; no CSS con clases generadas.
