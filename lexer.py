# lexer.py
import re
from typing import List, Dict, Optional, Tuple, Set

# Reglas regex para puntuación y operadores (los identificadores, números y
# cadenas se procesan con AFD / lógica dedicada más abajo).
REGEX_REGLAS = [
    ('OP_ARIT',       r'[+\-*/]'),
    ('ASIGNACION',    r'='),
    ('PARENTESIS_IZQ',r'\('),
    ('PARENTESIS_DER',r'\)'),
    ('LLAVE_IZQ',     r'\{'),
    ('LLAVE_DER',     r'\}'),
    ('COMA',          r','),
    ('DOS_PUNTOS',    r':'),
    ('PUNTO_COMA',    r';'),
]

# Palabras reservadas del lenguaje MiniCode.
PALABRAS_RESERVADAS = {
    'if': 'IF',
    'entero': 'TIPO',
    'real': 'TIPO',
    'cadena': 'TIPO',
}

TIPOS_DATOS = ('entero', 'real', 'cadena')

LETRAS = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ'
DIGITOS = '0123456789'


class AFD:
    """Autómata Finito Determinista genérico."""

    def __init__(self, nombre: str, estados: Set[str], alfabeto: Set[str],
                 transiciones: Dict[Tuple[str, str], str], estado_inicial: str,
                 estados_aceptacion: Set[str], estado_trampa: Optional[str] = "qd",
                 etiquetas: Optional[Dict[str, str]] = None):
        self.nombre = nombre
        self.estados = estados
        self.alfabeto = alfabeto
        self.transiciones = transiciones
        self.estado_inicial = estado_inicial
        self.estados_aceptacion = estados_aceptacion
        self.estado_trampa = estado_trampa
        # Mapa opcional símbolo -> etiqueta de clase (para tablas legibles)
        self.etiquetas = etiquetas or {}

    def procesar(self, cadena: str) -> Tuple[bool, List[Dict]]:
        """Procesa una cadena y retorna (aceptado, traza_estados)."""
        estado_actual = self.estado_inicial
        traza = [{'estado': estado_actual, 'caracter': '', 'es_inicial': True}]

        for i, char in enumerate(cadena):
            clave = (estado_actual, char)
            if char not in self.alfabeto or clave not in self.transiciones:
                estado_siguiente = self.estado_trampa if self.estado_trampa else 'RECHAZO'
                traza.append({
                    'estado': estado_siguiente,
                    'caracter': char,
                    'posicion': i,
                    'error': f"Transición no válida δ({estado_actual}, '{char}') -> {estado_siguiente}"
                })
                estado_actual = estado_siguiente
                break

            estado_actual = self.transiciones[clave]
            traza.append({
                'estado': estado_actual,
                'caracter': char,
                'posicion': i
            })
            if estado_actual == self.estado_trampa:
                break

        aceptado = estado_actual in self.estados_aceptacion
        return aceptado, traza

    def _etiqueta(self, simbolo: str) -> str:
        return self.etiquetas.get(simbolo, simbolo)

    def obtener_tabla_transiciones(self) -> List[Dict]:
        """Retorna la tabla de transiciones completa (incluye transiciones a trampa)."""
        tabla = []
        for (origen, simbolo), destino in sorted(self.transiciones.items()):
            tabla.append({
                'origen': origen,
                'simbolo': self._etiqueta(simbolo),
                'destino': destino,
                'es_aceptacion': destino in self.estados_aceptacion,
                'es_inicial': origen == self.estado_inicial
            })
        return tabla

    def obtener_tabla_transiciones_limpia(self) -> List[Dict]:
        """
        Retorna tabla de transiciones agrupando símbolos por clase y agrupando
        todas las transiciones al estado trampa en una sola fila [Otros caracteres].
        """
        if not self.estado_trampa:
            return self.obtener_tabla_transiciones()

        # trans_por_origen[origen] = {'validas': {(etiqueta, destino): set(simbolos)}, 'a_trampa': bool}
        trans_por_origen = {}
        for (origen, simbolo), destino in self.transiciones.items():
            grupo = trans_por_origen.setdefault(
                origen, {'validas': {}, 'a_trampa': False})
            if destino == self.estado_trampa:
                grupo['a_trampa'] = True
            else:
                clave = (self._etiqueta(simbolo), destino)
                grupo['validas'].setdefault(clave, True)

        tabla = []
        for origen in sorted(trans_por_origen.keys()):
            grupo = trans_por_origen[origen]
            for (etiqueta, destino) in sorted(grupo['validas'].keys()):
                tabla.append({
                    'origen': origen,
                    'simbolo': etiqueta,
                    'destino': destino,
                    'es_aceptacion': destino in self.estados_aceptacion,
                    'es_inicial': origen == self.estado_inicial
                })
            if grupo['a_trampa']:
                tabla.append({
                    'origen': origen,
                    'simbolo': '[Otros caracteres]',
                    'destino': self.estado_trampa,
                    'es_aceptacion': False,
                    'es_inicial': origen == self.estado_inicial
                })

        return tabla


# ======================================================================
# AUTÓMATAS FINITOS
# ======================================================================

# --- AFD Palabra Reservada "if" ---
def crear_afd_if() -> AFD:
    """
    AFD para la palabra reservada 'if'.
    Estados: q0 (inicial), q1 (leyó 'i'), q2 (leyó 'f', aceptación), qd (trampa).
    """
    estados = {'q0', 'q1', 'q2', 'qd'}
    alfabeto = set(LETRAS + DIGITOS + '_')
    transiciones = {}

    transiciones[('q0', 'i')] = 'q1'
    for c in alfabeto:
        if c != 'i':
            transiciones[('q0', c)] = 'qd'

    transiciones[('q1', 'f')] = 'q2'
    for c in alfabeto:
        if c != 'f':
            transiciones[('q1', c)] = 'qd'

    for c in alfabeto:
        transiciones[('q2', c)] = 'qd'
        transiciones[('qd', c)] = 'qd'

    return AFD(
        nombre="AFD Palabra Reservada 'if'",
        estados=estados,
        alfabeto=alfabeto,
        transiciones=transiciones,
        estado_inicial='q0',
        estados_aceptacion={'q2'},
        estado_trampa='qd'
    )


# --- AFD Identificador general [a-zA-Z_][a-zA-Z0-9_]* ---
def crear_afd_identificador() -> AFD:
    """
    AFD para identificadores estándar de MiniCode.
    Regla: [a-zA-Z_][a-zA-Z0-9_]*
    (Acepta nombres como edad, nombre, x, resultado, a01, b11).
    """
    estados = {'q0', 'q1', 'qd'}
    alfabeto = set(LETRAS + DIGITOS + '_')
    transiciones = {}
    etiquetas = {}

    for c in LETRAS + '_':
        transiciones[('q0', c)] = 'q1'
        etiquetas[c] = 'letra'
    for c in DIGITOS:
        transiciones[('q0', c)] = 'qd'
        etiquetas[c] = 'dígito'
    for c in alfabeto:
        transiciones[('q1', c)] = 'q1'
        transiciones[('qd', c)] = 'qd'

    return AFD(
        nombre="AFD Identificador [a-zA-Z_][a-zA-Z0-9_]*",
        estados=estados,
        alfabeto=alfabeto,
        transiciones=transiciones,
        estado_inicial='q0',
        estados_aceptacion={'q1'},
        estado_trampa='qd',
        etiquetas=etiquetas
    )


# --- AFD Entero [0-9]+ ---
def crear_afd_entero() -> AFD:
    """AFD para números enteros: [0-9]+."""
    estados = {'q0', 'q1', 'qd'}
    alfabeto = set(DIGITOS)
    transiciones = {}
    etiquetas = {c: 'dígito' for c in DIGITOS}

    for c in DIGITOS:
        transiciones[('q0', c)] = 'q1'
        transiciones[('q1', c)] = 'q1'

    return AFD(
        nombre="AFD Entero [0-9]+",
        estados=estados,
        alfabeto=alfabeto,
        transiciones=transiciones,
        estado_inicial='q0',
        estados_aceptacion={'q1'},
        estado_trampa='qd',
        etiquetas=etiquetas
    )


# --- AFD Real [0-9]+.[0-9]+ ---
def crear_afd_real() -> AFD:
    r"""AFD para números reales: [0-9]+\.[0-9]+."""
    estados = {'q0', 'q1', 'q2', 'q3', 'qd'}
    alfabeto = set(DIGITOS) | {'.'}
    transiciones = {}
    etiquetas = {c: 'dígito' for c in DIGITOS}
    etiquetas['.'] = '.'

    for c in DIGITOS:
        transiciones[('q0', c)] = 'q1'
    transiciones[('q0', '.')] = 'qd'  # no puede empezar con punto

    for c in DIGITOS:
        transiciones[('q1', c)] = 'q1'
    transiciones[('q1', '.')] = 'q2'

    for c in DIGITOS:
        transiciones[('q2', c)] = 'q3'
    transiciones[('q2', '.')] = 'qd'  # doble punto inválido

    for c in DIGITOS:
        transiciones[('q3', c)] = 'q3'
    transiciones[('q3', '.')] = 'qd'

    return AFD(
        nombre="AFD Real [0-9]+.[0-9]+",
        estados=estados,
        alfabeto=alfabeto,
        transiciones=transiciones,
        estado_inicial='q0',
        estados_aceptacion={'q3'},
        estado_trampa='qd',
        etiquetas=etiquetas
    )


# --- AFD Cadenas binarias que terminan en "01" ---
def crear_afd_binario_01() -> AFD:
    """AFD para cadenas binarias que terminan exactamente en '01'."""
    estados = {'q0', 'q1', 'q2', 'qd'}
    alfabeto = {'0', '1'}
    transiciones = {
        ('q0', '0'): 'q1',
        ('q0', '1'): 'q0',
        ('q1', '0'): 'q1',
        ('q1', '1'): 'q2',
        ('q2', '0'): 'q1',
        ('q2', '1'): 'q0',
    }
    return AFD(
        nombre="AFD Binario terminado en 01",
        estados=estados,
        alfabeto=alfabeto,
        transiciones=transiciones,
        estado_inicial='q0',
        estados_aceptacion={'q2'},
        estado_trampa='qd'
    )


# --- AFD Cadenas binarias que contienen "00" o "11" ---
def crear_afd_binario_00_11() -> AFD:
    """AFD para cadenas binarias que contienen '00' o '11'."""
    estados = {'q0', 'q1', 'q2', 'q3', 'qd'}
    alfabeto = {'0', '1'}
    transiciones = {
        ('q0', '0'): 'q1',
        ('q0', '1'): 'q2',
        ('q1', '0'): 'q3',
        ('q1', '1'): 'q2',
        ('q2', '0'): 'q1',
        ('q2', '1'): 'q3',
        ('q3', '0'): 'q3',
        ('q3', '1'): 'q3',
    }
    return AFD(
        nombre="AFD Binario contiene 00 o 11",
        estados=estados,
        alfabeto=alfabeto,
        transiciones=transiciones,
        estado_inicial='q0',
        estados_aceptacion={'q3'},
        estado_trampa='qd'
    )


# Instancias globales de los AFDs
AFD_IF = crear_afd_if()
AFD_ID = crear_afd_identificador()
AFD_ENTERO = crear_afd_entero()
AFD_REAL = crear_afd_real()
AFD_BIN_01 = crear_afd_binario_01()
AFD_BIN_00_11 = crear_afd_binario_00_11()


def analizar_con_afd(codigo_fuente: str) -> Tuple[List[Dict], Dict[str, List[Dict]]]:
    """
    Analiza el código fuente de MiniCode usando los AFDs para:
    palabra reservada 'if', identificadores, enteros, reales y secuencias binarias.
    Los operadores y la puntuación se reconocen con expresiones regulares.
    """
    tokens: List[Dict] = []
    trazas_afd: Dict[str, List[Dict]] = {
        'if': [],
        'identificador': [],
        'entero': [],
        'real': [],
        'binario_01': [],
        'binario_00_11': [],
    }
    errores_lexicos: List[Dict] = []
    linea_actual = 1
    pos = 0
    largo = len(codigo_fuente)

    def agregar_traza(clave, lexema, aceptado, traza):
        trazas_afd[clave].append({
            'lexema': lexema, 'aceptado': aceptado,
            'traza': traza, 'linea': linea_actual
        })

    while pos < largo:
        char = codigo_fuente[pos]

        if char == '\n':
            linea_actual += 1
            pos += 1
            continue
        if char in ' \t\r':
            pos += 1
            continue

        # --- Comentarios de línea: // ... y # ... (se ignoran) ---
        if codigo_fuente[pos:pos+2] == '//' or char == '#':
            while pos < largo and codigo_fuente[pos] != '\n':
                pos += 1
            continue

        # --- Identificadores y palabras reservadas ---
        if char in LETRAS or char == '_':
            inicio = pos
            while pos < largo and (
                    codigo_fuente[pos] in LETRAS + DIGITOS or codigo_fuente[pos] == '_'):
                pos += 1
            lexema = codigo_fuente[inicio:pos]

            aceptado, traza = AFD_ID.procesar(lexema)
            agregar_traza('identificador', lexema, aceptado, traza)

            if lexema in PALABRAS_RESERVADAS:
                tipo = PALABRAS_RESERVADAS[lexema]
                if tipo == 'IF':
                    aceptado_if, traza_if = AFD_IF.procesar(lexema)
                    agregar_traza('if', lexema, aceptado_if, traza_if)
                tokens.append({'tipo': tipo, 'valor': lexema, 'linea': linea_actual})
            else:
                tokens.append({'tipo': 'ID', 'valor': lexema, 'linea': linea_actual})
            continue

        # --- Números: real, entero o secuencia binaria ---
        if char in DIGITOS:
            inicio = pos
            while pos < largo and codigo_fuente[pos] in DIGITOS:
                pos += 1
            parte_entera = codigo_fuente[inicio:pos]

            # ¿Es un real? (dígitos '.' dígitos)
            if pos < largo and codigo_fuente[pos] == '.' and \
                    pos + 1 < largo and codigo_fuente[pos + 1] in DIGITOS:
                pos += 1  # consume '.'
                while pos < largo and codigo_fuente[pos] in DIGITOS:
                    pos += 1
                lexema = codigo_fuente[inicio:pos]
                aceptado, traza = AFD_REAL.procesar(lexema)
                agregar_traza('real', lexema, aceptado, traza)
                tokens.append({'tipo': 'REAL', 'valor': lexema, 'linea': linea_actual})
                continue

            lexema = parte_entera
            # Clasificación binaria para los Retos 2 y 4 (solo dígitos 0/1)
            if all(d in ('0', '1') for d in lexema):
                es_01, traza_01 = AFD_BIN_01.procesar(lexema)
                es_00_11, traza_00_11 = AFD_BIN_00_11.procesar(lexema)
                if es_01:
                    agregar_traza('binario_01', lexema, True, traza_01)
                    tokens.append({'tipo': 'BINARIO_01', 'valor': lexema, 'linea': linea_actual})
                    continue
                if es_00_11:
                    agregar_traza('binario_00_11', lexema, True, traza_00_11)
                    tokens.append({'tipo': 'BINARIO_00_11', 'valor': lexema, 'linea': linea_actual})
                    continue

            aceptado, traza = AFD_ENTERO.procesar(lexema)
            agregar_traza('entero', lexema, aceptado, traza)
            tokens.append({'tipo': 'ENTERO', 'valor': lexema, 'linea': linea_actual})
            continue

        # --- Cadenas de texto ---
        if char == '"':
            inicio = pos
            pos += 1
            while pos < largo and codigo_fuente[pos] != '"' and codigo_fuente[pos] != '\n':
                pos += 1
            if pos < largo and codigo_fuente[pos] == '"':
                pos += 1
                lexema = codigo_fuente[inicio:pos]
                tokens.append({'tipo': 'CADENA', 'valor': lexema, 'linea': linea_actual})
            else:
                lexema = codigo_fuente[inicio:pos]
                errores_lexicos.append({
                    'valor': lexema, 'linea': linea_actual,
                    'mensaje': "Cadena sin cerrar (falta comilla doble)"
                })
                tokens.append({'tipo': 'MISMATCH', 'valor': lexema, 'linea': linea_actual})
            continue

        # --- Operadores y puntuación ---
        coincidencia = None
        for nombre, patron in REGEX_REGLAS:
            match = re.match(patron, codigo_fuente[pos:])
            if match:
                coincidencia = (nombre, match.group())
                break

        if coincidencia:
            tipo, valor = coincidencia
            tokens.append({'tipo': tipo, 'valor': valor, 'linea': linea_actual})
            pos += len(valor)
        else:
            tokens.append({'tipo': 'MISMATCH', 'valor': char, 'linea': linea_actual})
            errores_lexicos.append({
                'valor': char, 'linea': linea_actual,
                'mensaje': f"Carácter no reconocido: '{char}'"
            })
            pos += 1

    trazas_afd['_errores'] = errores_lexicos
    return tokens, trazas_afd


def analizar_codigo(codigo_fuente: str) -> Optional[List[Dict]]:
    tokens, _ = analizar_con_afd(codigo_fuente)
    return tokens


def obtener_afds() -> Dict[str, AFD]:
    return {
        'if': AFD_IF,
        'identificador': AFD_ID,
        'entero': AFD_ENTERO,
        'real': AFD_REAL,
        'binario_01': AFD_BIN_01,
        'binario_00_11': AFD_BIN_00_11,
    }
