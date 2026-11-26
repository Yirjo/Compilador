# semantico.py
"""
Analizador semántico para el lenguaje MiniCode.

Incluye:
- TablaSimbolos: almacena las variables declaradas durante el análisis.
- AnalizadorSemantico: recorre el AST y verifica las reglas semánticas.
"""

from typing import List, Dict, Optional, Any

# Tipos de dato válidos del lenguaje
ENTERO = "entero"
REAL = "real"
CADENA = "cadena"

NUMERICOS = (ENTERO, REAL)
TIPOS_VALIDOS = (ENTERO, REAL, CADENA)


class Simbolo:
    """Representa una variable declarada en la Tabla de Símbolos."""

    def __init__(self, nombre: str, tipo: str, linea: int,
                 ambito: str = "global", inicializada: bool = False):
        self.nombre = nombre
        self.tipo = tipo
        self.ambito = ambito
        self.linea = linea
        self.inicializada = inicializada

    def to_dict(self) -> Dict[str, Any]:
        return {
            "nombre": self.nombre,
            "tipo": self.tipo,
            "ambito": self.ambito,
            "linea": self.linea,
            "inicializada": self.inicializada,
        }

    def __repr__(self) -> str:
        return f"Simbolo({self.nombre}, {self.tipo}, {self.ambito}, L{self.linea}, init={self.inicializada})"


class TablaSimbolos:
    """Tabla de símbolos con ámbitos (global por defecto)."""

    def __init__(self):
        # Diccionario indexado por clave (ambito, nombre) para soportar ámbitos
        self._simbolos: Dict[tuple, Simbolo] = {}
        self.ambito_actual = "global"

    def declarar(self, nombre: str, tipo: str, linea: int,
                 inicializada: bool = False, ambito: Optional[str] = None) -> Optional[Simbolo]:
        """
        Declara una variable. Retorna el símbolo creado o None si ya existía
        en el mismo ámbito (declaración duplicada).
        """
        amb = ambito or self.ambito_actual
        clave = (amb, nombre)
        if clave in self._simbolos:
            return None
        simbolo = Simbolo(nombre, tipo, linea, amb, inicializada)
        self._simbolos[clave] = simbolo
        return simbolo

    def buscar(self, nombre: str, ambito: Optional[str] = None) -> Optional[Simbolo]:
        amb = ambito or self.ambito_actual
        # Buscar en el ámbito actual y, si no, en el global
        simbolo = self._simbolos.get((amb, nombre))
        if simbolo is None and amb != "global":
            simbolo = self._simbolos.get(("global", nombre))
        return simbolo

    def existe(self, nombre: str, ambito: Optional[str] = None) -> bool:
        return self.buscar(nombre, ambito) is not None

    def marcar_inicializada(self, nombre: str, ambito: Optional[str] = None) -> None:
        simbolo = self.buscar(nombre, ambito)
        if simbolo:
            simbolo.inicializada = True

    def listar(self) -> List[Dict[str, Any]]:
        return [s.to_dict() for s in self._simbolos.values()]

    def __len__(self):
        return len(self._simbolos)


class AnalizadorSemantico:
    """
    Recorre el AST de MiniCode y aplica las reglas semánticas
    [SEM-01] a [SEM-04], generando un reporte detallado de errores.
    """

    def __init__(self, ast: Optional[Dict]):
        self.ast = ast
        self.tabla = TablaSimbolos()
        self.errores: List[Dict[str, Any]] = []

    # ------------------------------------------------------------------
    # UTILIDADES
    # ------------------------------------------------------------------
    def _registrar_error(self, codigo: str, linea: int, expresion: str,
                         tipo_esperado: str, tipo_recibido: str, descripcion: str):
        self.errores.append({
            "codigo": codigo,
            "linea": linea,
            "expresion": expresion,
            "tipo_esperado": tipo_esperado,
            "tipo_recibido": tipo_recibido,
            "descripcion": descripcion,
        })

    @staticmethod
    def formatear_error(error: Dict[str, Any]) -> str:
        """Devuelve el error en el formato estructurado solicitado."""
        tipo_esperado = error.get("tipo_esperado") or "N/A"
        tipo_recibido = error.get("tipo_recibido") or "N/A"
        return (
            f"[{error['codigo']}] Error semántico\n\n"
            f"Línea: {error['linea']}\n"
            f"Variable / Expresión: {error['expresion']}\n"
            f"Tipo esperado: {tipo_esperado}\n"
            f"Tipo recibido: {tipo_recibido}\n\n"
            f"Descripción:\n"
            f"{error['descripcion']}\n"
        )

    def reporte_texto(self) -> str:
        if not self.errores:
            return "✅ ANÁLISIS SEMÁNTICO EXITOSO: no se encontraron errores.\n"
        partes = [self.formatear_error(e) for e in self.errores]
        cabecera = (f"❌ ANÁLISIS SEMÁNTICO: {len(self.errores)} "
                    f"error(es) detectado(s).\n" + "=" * 60 + "\n\n")
        return cabecera + ("\n" + "-" * 60 + "\n").join(partes)

    # ------------------------------------------------------------------
    # RECORRIDO PRINCIPAL
    # ------------------------------------------------------------------
    def analizar(self) -> List[Dict[str, Any]]:
        if not self.ast:
            return self.errores

        nodo = self.ast
        if nodo.get("Nodo") == "Programa":
            for sentencia in nodo.get("Hijos", []):
                self._analizar_sentencia(sentencia)
        else:
            self._analizar_sentencia(nodo)

        return self.errores

    def _analizar_sentencia(self, nodo: Optional[Dict]):
        if not nodo:
            return
        tipo_nodo = nodo.get("Nodo")

        if tipo_nodo == "Declaracion":
            self._analizar_declaracion(nodo)
        elif tipo_nodo == "Asignacion":
            self._analizar_asignacion(nodo)
        elif tipo_nodo == "IfStmt":
            self._analizar_if(nodo)
        elif tipo_nodo in ("Identificador", "BinOp", "Negacion", "Entero", "Real", "Cadena"):
            # Expresión suelta
            self.inferir_tipo(nodo)

    # ------------------------------------------------------------------
    # DECLARACIÓN  (SEM-02, SEM-03)
    # ------------------------------------------------------------------
    def _analizar_declaracion(self, nodo: Dict):
        nombre = nodo.get("Variable")
        tipo = nodo.get("Tipo")
        linea = nodo.get("linea", 0)
        inicializada = nodo.get("Inicializada", False)
        expr = nodo.get("Expresion")

        # SEM-02: declaración duplicada
        if self.tabla.existe(nombre):
            self._registrar_error(
                "SEM-02", linea, nombre,
                tipo_esperado="N/A",
                tipo_recibido=tipo,
                descripcion=(f"La variable '{nombre}' ya fue declarada previamente "
                             f"en el ámbito '{self.tabla.ambito_actual}'. No se puede "
                             f"declarar dos veces el mismo identificador.")
            )
            # No se sobrescribe la declaración original.
            # Aun así se analiza la expresión por posibles errores internos.
            if expr is not None:
                self.inferir_tipo(expr)
            return

        # SEM-03: verificar tipo de la expresión de inicialización
        inicializada_final = inicializada
        if expr is not None:
            tipo_expr = self.inferir_tipo(expr)
            if tipo_expr == "desconocido":
                # La expresión tuvo un error previo (SEM-01/SEM-04): no se marca
                # como inicializada y no se emite un SEM-03 en cascada.
                inicializada_final = False
            elif not self._tipo_compatible(tipo, tipo_expr):
                self._registrar_error(
                    "SEM-03", linea, nombre,
                    tipo_esperado=tipo,
                    tipo_recibido=tipo_expr,
                    descripcion=(f"No se puede inicializar la variable '{nombre}' de tipo "
                                 f"'{tipo}' con un valor de tipo '{tipo_expr}'. "
                                 f"Los tipos son incompatibles en la asignación.")
                )
                inicializada_final = False

        # Declarar el símbolo en la tabla (inicializada = False si falló la init)
        self.tabla.declarar(nombre, tipo, linea, inicializada_final)

    # ------------------------------------------------------------------
    # ASIGNACIÓN  (SEM-01, SEM-03)
    # ------------------------------------------------------------------
    def _analizar_asignacion(self, nodo: Dict):
        nombre = nodo.get("Variable")
        linea = nodo.get("linea", 0)
        expr = nodo.get("Expresion")

        simbolo = self.tabla.buscar(nombre)
        if simbolo is None:
            # SEM-01: variable no declarada (lado izquierdo)
            self._registrar_error(
                "SEM-01", linea, nombre,
                tipo_esperado="entero / real / cadena",
                tipo_recibido="no declarada",
                descripcion=(f"La variable '{nombre}' se está asignando pero no fue "
                             f"declarada previamente en la tabla de símbolos.")
            )
            # Analizar la expresión igualmente
            if expr is not None:
                self.inferir_tipo(expr)
            return

        if expr is not None:
            tipo_expr = self.inferir_tipo(expr)
            if tipo_expr == "desconocido":
                # Hubo un error previo en la expresión: no emitir SEM-03 en
                # cascada y NO marcar la variable como inicializada.
                pass
            elif not self._tipo_compatible(simbolo.tipo, tipo_expr):
                self._registrar_error(
                    "SEM-03", linea, nombre,
                    tipo_esperado=simbolo.tipo,
                    tipo_recibido=tipo_expr,
                    descripcion=(f"No se puede asignar un valor de tipo '{tipo_expr}' a la "
                                 f"variable '{nombre}' de tipo '{simbolo.tipo}'. "
                                 f"Los tipos son incompatibles.")
                )
            else:
                # Asignación 100% válida: marcar como inicializada.
                self.tabla.marcar_inicializada(nombre)

    # ------------------------------------------------------------------
    # CONDICIONAL  (SEM-01)
    # ------------------------------------------------------------------
    def _analizar_if(self, nodo: Dict):
        condicion = nodo.get("Condicion")
        if condicion is not None:
            tipo_condicion = self.inferir_tipo(condicion)
            if tipo_condicion == CADENA:
                self._registrar_error(
                    "SEM-04", nodo.get("linea", 0),
                    self._texto_expresion(condicion),
                    tipo_esperado="entero o real",
                    tipo_recibido=tipo_condicion,
                    descripcion=("La condición del 'if' espera una expresión numérica "
                                 "(entero o real), no una expresión de tipo 'cadena'.")
                )

    # ------------------------------------------------------------------
    # INFERENCIA DE TIPOS  (SEM-01, SEM-04)
    # ------------------------------------------------------------------
    def inferir_tipo(self, nodo: Optional[Dict]) -> str:
        """
        Infiere el tipo de una expresión. Retorna 'entero', 'real', 'cadena'
        o 'desconocido'; y registra errores semánticos si corresponde.
        """
        if not isinstance(nodo, dict):
            return "desconocido"

        clase = nodo.get("Nodo")
        linea = nodo.get("linea", 0)

        if clase == "Entero":
            return ENTERO
        if clase == "Real":
            return REAL
        if clase == "Cadena":
            return CADENA

        if clase == "Identificador":
            nombre = nodo.get("Valor")
            simbolo = self.tabla.buscar(nombre)
            if simbolo is None:
                # SEM-01: variable no declarada
                self._registrar_error(
                    "SEM-01", linea, nombre,
                    tipo_esperado="N/A",
                    tipo_recibido="no declarada",
                    descripcion=(f"La variable '{nombre}' se usa en una expresión pero no "
                                 f"fue declarada en la tabla de símbolos.")
                )
                return "desconocido"
            if not simbolo.inicializada:
                # SEM-05: variable declarada pero sin inicializar (distinto de no declarada)
                self._registrar_error(
                    "SEM-05", linea, nombre,
                    tipo_esperado=simbolo.tipo,
                    tipo_recibido="sin inicializar",
                    descripcion=(f"La variable '{nombre}' está declarada pero no ha sido "
                                 f"inicializada. Su valor es indeterminado en tiempo de "
                                 f"ejecución.")
                )
            return simbolo.tipo

        if clase == "Negacion":
            return self._inferir_negacion(nodo)

        if clase == "BinOp":
            return self._inferir_binop(nodo)

        return "desconocido"

    def _inferir_negacion(self, nodo: Dict) -> str:
        """Operador unario negativo: solo válido sobre operandos numéricos."""
        linea = nodo.get("linea", 0)
        operando = nodo.get("Operando")
        tipo_operando = self.inferir_tipo(operando)

        if tipo_operando == "desconocido":
            return "desconocido"
        if tipo_operando in NUMERICOS:
            return tipo_operando

        # Niegación sobre 'cadena'
        self._registrar_error(
            "SEM-04", linea, f"-{self._texto_expresion(operando)}",
            tipo_esperado="entero o real",
            tipo_recibido=tipo_operando,
            descripcion=("El operador unario '-' solo es válido sobre operandos "
                         "numéricos (entero o real), no sobre 'cadena'.")
        )
        return "desconocido"

    def _inferir_binop(self, nodo: Dict) -> str:
        """Aplica las reglas de [SEM-04] sobre una operación binaria."""
        op = nodo.get("Op")
        linea = nodo.get("linea", 0)
        izq = self.inferir_tipo(nodo.get("Izq"))
        der = self.inferir_tipo(nodo.get("Der"))

        # Si alguno es desconocido, no se puede concluir el tipo (ya hubo error)
        if izq == "desconocido" or der == "desconocido":
            return "desconocido"

        desc_izq_der = f"{self._texto_expresion(nodo.get('Izq'))} {op} {self._texto_expresion(nodo.get('Der'))}"

        # Cadena con cadena
        if izq == CADENA and der == CADENA:
            if op == "+":
                return CADENA
            self._registrar_error(
                "SEM-04", linea, desc_izq_der,
                tipo_esperado="N/A (operador no válido para cadena)",
                tipo_recibido=f"{izq} {op} {der}",
                descripcion=(f"El operador '{op}' no es válido entre dos operandos de tipo "
                             f"'cadena'. Solo se permite '+' para concatenación.")
            )
            return "desconocido"

        # Cadena con numérico (o viceversa)
        if CADENA in (izq, der):
            self._registrar_error(
                "SEM-04", linea, desc_izq_der,
                tipo_esperado="mismo tipo (numérico o cadena)",
                tipo_recibido=f"{izq} {op} {der}",
                descripcion=(f"No se puede aplicar el operador '{op}' entre un valor de tipo "
                             f"'cadena' y uno de tipo numérico. Tipos incompatibles.")
            )
            return "desconocido"

        # Ambos numéricos
        if izq in NUMERICOS and der in NUMERICOS:
            if izq == REAL or der == REAL:
                return REAL
            return ENTERO

        return "desconocido"

    # ------------------------------------------------------------------
    # REGLAS DE COMPATIBILIDAD
    # ------------------------------------------------------------------
    @staticmethod
    def _tipo_compatible(tipo_destino: str, tipo_origen: str) -> bool:
        """
        Reglas de compatibilidad para asignación/inicialización:
          - Tipos idénticos: válido.
          - entero -> real: válido (promoción implícita).
          - real   -> entero: inválido (pérdida de precisión).
          - cadena <-> numérico: inválido.
          - origen 'desconocido': no se reporta aquí (ya se reportó antes).
        """
        if tipo_origen == "desconocido":
            return True
        if tipo_destino == tipo_origen:
            return True
        if tipo_destino == REAL and tipo_origen == ENTERO:
            return True
        return False

    @staticmethod
    def _texto_expresion(nodo) -> str:
        if not isinstance(nodo, dict):
            return "?"
        clase = nodo.get("Nodo")
        if clase == "Identificador":
            return nodo.get("Valor", "?")
        if clase in ("Entero", "Real", "Cadena"):
            return str(nodo.get("Valor", "?"))
        if clase == "BinOp":
            izq = AnalizadorSemantico._texto_expresion(nodo.get("Izq"))
            der = AnalizadorSemantico._texto_expresion(nodo.get("Der"))
            return f"({izq} {nodo.get('Op')} {der})"
        if clase == "Negacion":
            return f"-{AnalizadorSemantico._texto_expresion(nodo.get('Operando'))}"
        return "?"


def analizar_semantica(ast: Optional[Dict]) -> Dict[str, Any]:
    """
    Punto de entrada de conveniencia.
    Retorna un diccionario con los errores, el reporte de texto y la tabla de símbolos.
    """
    analizador = AnalizadorSemantico(ast)
    errores = analizador.analizar()
    return {
        "errores": errores,
        "reporte": analizador.reporte_texto(),
        "tabla_simbolos": analizador.tabla.listar(),
        "exito": len(errores) == 0,
    }
