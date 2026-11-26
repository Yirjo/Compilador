# Compilador MiniCode - Análisis Léxico, Sintáctico, Semántico y Autómatas Finitos

Proyecto académico desarrollado para la materia **Compiladores** en la **Universidad de La Guajira**.

## Autores
- **Saith Moises Martinez Vergara**
- **Yair Ospino**
- **Luís Lopez**

---

## Descripción del Proyecto

Aplicación de escritorio desarrollada en **Python** que integra cuatro fases del diseño de un compilador sobre el lenguaje académico **MiniCode**:

1. **Análisis Léxico (Lexer):** Escanea el código fuente y extrae el listado de tokens válidos. Los componentes principales (palabra reservada `if`, tipos `entero`/`real`/`cadena`, identificadores, enteros, reales y cadenas binarias) se validan mediante **Autómatas Finitos Deterministas (AFD)**.
2. **Análisis Sintáctico (Parser):** Valida la gramática con un analizador descendente recursivo, respetando la **precedencia de operadores** y los **paréntesis**, y genera dos representaciones:
   - **AST** (Árbol de Sintaxis Abstracta) resumido en formato JSON.
   - **Árbol de Derivación (Parse Tree)** completo, con símbolos Terminales y No Terminales y las reglas gramaticales aplicadas.
3. **Análisis Semántico:** Recorre el AST con una **Tabla de Símbolos** y aplica las reglas **SEM-01 a SEM-04**, emitiendo un reporte detallado de errores.
4. **Autómatas Finitos:** Tablas de transición δ(Estado, Símbolo) → Estado Destino y trazas de evaluación paso a paso de cada lexema.

---

## Arquitectura del Proyecto

```
compilador/
├── main.py        # Punto de entrada: lanza la interfaz gráfica
├── lexer.py       # Análisis léxico + definición de los AFD
├── parser.py      # Análisis sintáctico, AST y Árbol de Derivación
├── semantico.py   # Analizador semántico + Tabla de Símbolos
├── interfaz.py    # Interfaz gráfica (tkinter)
└── README.md
```

- **`lexer.py`** — `analizar_con_afd()` tokeniza el código y registra las trazas de cada AFD.
- **`parser.py`** — `AnalizadorSintactico` produce el AST (con número de línea por nodo) y el Parse Tree.
- **`semantico.py`** — `TablaSimbolos` y `AnalizadorSemantico` (reglas SEM-01 a SEM-04).
- **`interfaz.py`** — Interfaz oscura con 5 pestañas; `main()` arranca el `mainloop`.
- **`main.py`** — Importa `main` de `interfaz` y lo ejecuta.

---

## Autómatas Finitos Implementados

| AFD | Descripción | Estados |
|-----|-------------|---------|
| **AFD_if** | Reconoce la palabra reservada `if` | q0, q1, q2 (aceptación), qd (trampa) |
| **AFD_ID** | Identificadores `[a-zA-Z_][a-zA-Z0-9_]*` | q0, q1 (aceptación), qd |
| **AFD_ENTERO** | Números enteros `[0-9]+` | q0, q1 (aceptación), qd |
| **AFD_REAL** | Números reales `[0-9]+\.[0-9]+` | q0, q1, q2, q3 (aceptación), qd |
| **AFD_BIN_01** | Cadenas binarias que terminan exactamente en `01` | q0, q1, q2 (aceptación), qd |
| **AFD_BIN_00_11** | Cadenas binarias que contienen `00` o `11` | q0, q1, q2, q3 (aceptación), qd |

> Las transiciones hacia el estado trampa `qd` se agrupan en una sola fila `[Otros caracteres] → qd` para una visualización limpia.

---

## Gramática de MiniCode

```
Programa        → ListaSentencias
ListaSentencias → Sentencia ListaSentencias | ε
Sentencia       → Declaracion | IfStmt | Asignacion | ExpresionStmt
Declaracion     → Tipo ID ( "=" Expresion )? ";"?
Tipo            → "entero" | "real" | "cadena"
IfStmt          → "if" Expresion
Asignacion      → ID "=" Expresion ";"?
Expresion       → Termino { ("+" | "-") Termino }
Termino         → Factor { ("*" | "/") Factor }
Factor          → "-" Factor | ENTERO | REAL | CADENA | ID | "(" Expresion ")"
```

La jerarquía `Expresion → Termino → Factor` garantiza que la multiplicación y división tengan mayor precedencia que la suma y resta, y que los paréntesis alteren la evaluación correctamente.

Los comentarios de línea iniciados con `//` o `#` son ignorados por el lexer.

---

## Análisis Semántico

### Tabla de Símbolos

Cada variable declarada se registra con los campos: `nombre`, `tipo`, `ambito`, `linea`, `inicializada`.

### Reglas semánticas

| Código | Regla |
|--------|-------|
| **SEM-01** | Variable no declarada (en asignación, expresión o `if`). |
| **SEM-02** | Declaración duplicada en el mismo ámbito (no sobrescribe la original). |
| **SEM-03** | Incompatibilidad de tipos en asignación (permite `entero → real`; prohíbe `real → entero` y `cadena ↔ numérico`). |
| **SEM-04** | Incompatibilidad de tipos en operaciones (`entero`/`real` combinables; `cadena + cadena` concatenación válida; el resto → error), incluido el operador unario `-`. |
| **SEM-05** | Variable declarada pero usada sin inicializar (advertencia diferenciada de SEM-01). |

Cada error se imprime con el bloque estructurado:

```text
[SEM-0X] Error semántico

Línea: <número de línea>
Variable / Expresión: <nombre>
Tipo esperado: <tipo esperado o N/A>
Tipo recibido: <tipo recibido o N/A>

Descripción:
<Explicación clara de por qué falló la regla>
```

---

## Interfaz Gráfica

Construida con **tkinter** en estilo oscuro profesional (tema tipo VS Code). Distribución a dos columnas:

- **Panel izquierdo:** título, selector de ejemplos de MiniCode, editor de código y botón **▶ Ejecutar MiniCode**.
- **Panel derecho:** sistema de pestañas (`ttk.Notebook`) con **5 pestañas**:
  1. **Análisis Léxico** — lista de tokens (con animación de máquina de escribir).
  2. **AST (JSON)** — árbol de sintaxis abstracta + botón para renderizarlo gráficamente.
  3. **Árbol de Derivación** — Parse Tree completo + botón para renderizarlo gráficamente.
  4. **Autómatas Finitos** — las tablas de transición y la traza de evaluación de lexemas.
  5. **Análisis Semántico** — Tabla de Símbolos y reporte de errores SEM-01 a SEM-05.

Los árboles se dibujan en **ventanas independientes** sobre un `Canvas` con **scroll horizontal y vertical** (arrastre con el mouse y `Shift + Rueda`), usando un cálculo real de **ancho de subárbol** que garantiza cero superposición y un margen izquierdo positivo.

### Casos de prueba incluidos

| # | Caso | Resultado esperado |
|---|------|--------------------|
| 1 | Programa correcto | ✅ Sin errores |
| 2 | Variable no declarada | **SEM-01** |
| 3 | Declaración duplicada | **SEM-02** |
| 4 | Asignación de tipos incompatibles | **SEM-03** |
| 5 | Operación entre tipos incompatibles | **SEM-04** |

---

## Requisitos del Sistema
- **Python 3.x** instalado en el equipo.
- Utiliza exclusivamente librerías nativas (`tkinter`, `re`, `json`), por lo que **no requiere instalaciones externas**.

---

## Cómo Ejecutar el Proyecto

1. Clonar o descargar el repositorio en tu equipo.
2. Abrir una terminal o línea de comandos en la carpeta raíz del proyecto.
3. Ejecutar el punto de entrada principal:

   ```bash
   python main.py
   ```

   (También puede ejecutarse directamente la interfaz con `python interfaz.py`.)

---

## Técnica del Árbol de Derivación y los Autómatas

- **Árbol de Derivación:** Se construye con la técnica de **análisis descendente recursivo**. A medida que cada función de parsing reconoce una regla gramatical, se genera en paralelo un nodo del Parse Tree que conserva tanto los símbolos No Terminales (p. ej. `Expresion`, `Termino`, `Factor`) como los Terminales (tokens concretos). El AST se genera simultáneamente como una versión resumida de ese mismo proceso.
- **Dibujado del árbol:** Cada nodo reserva el **ancho exacto de su subárbol** (suma de anchos de hijos + `padding` de 25 px entre hermanos), lo que garantiza cero superposición; luego se desplazan todas las coordenadas para mantener un margen izquierdo positivo.
- **Autómatas Finitos:** Se modelan como objetos `AFD` con estados, alfabeto, función de transición δ, estado inicial y estados de aceptación. El lexer evalúa cada lexema contra el autómata correspondiente y registra la traza de transiciones, que la interfaz muestra en tiempo de ejecución.
- **Análisis Semántico:** Recorrido del AST con inferencia de tipos; solo se ejecuta cuando las fases léxica y sintáctica no reportaron errores, evitando mostrar una Tabla de Símbolos inconsistente.
