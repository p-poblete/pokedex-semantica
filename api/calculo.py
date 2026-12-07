"""Cálculos puros: efectividad de tipos (§3.1) y estadísticas reales."""
import unicodedata

TIPOS = ("normal", "fuego", "agua", "electrico", "planta", "hielo", "lucha", "veneno", "tierra", "volador",
         "psiquico", "bicho", "roca", "fantasma", "dragon", "siniestro", "acero", "hada")

# clave de estadística -> (sufijo de iv/ev, propiedad base, IRI local de la estadística)
STATS = {
    "ps": ("Ps", "psBase", "stat-hp"),
    "ataque": ("Ataque", "ataqueBase", "stat-attack"),
    "defensa": ("Defensa", "defensaBase", "stat-defense"),
    "ataqueEsp": ("AtaqueEsp", "ataqueEspBase", "stat-special-attack"),
    "defensaEsp": ("DefensaEsp", "defensaEspBase", "stat-special-defense"),
    "velocidad": ("Velocidad", "velocidadBase", "stat-speed"),
}


def slug_tipo(texto: str) -> str | None:
    """'Eléctrico' -> 'electrico'; None si no es uno de los 18 tipos (lista blanca)."""
    s = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().strip().lower()
    return s if s in TIPOS else None


def multiplicador(tipos_defensor: list[str], atacante: str, tabla: dict[str, dict[str, set[str]]]) -> int | float:
    """Suma de exponentes (+1 débil, -1 resistente) con bandera de inmunidad: 0 o 2^suma."""
    suma = 0
    for t in tipos_defensor:
        rel = tabla.get(t, {})
        if atacante in rel.get("inmune", ()):
            return 0
        suma += (atacante in rel.get("debil", ())) - (atacante in rel.get("resiste", ()))
    return 2 ** suma


def estadistica_real(clave: str, base: int, iv: int, ev: int, nivel: int, naturaleza: int = 100) -> int:
    """Fórmula estándar; `naturaleza` en porcentaje (110, 100 o 90) para evitar errores de coma flotante."""
    nucleo = (2 * base + iv + ev // 4) * nivel // 100
    if clave == "ps":
        return nucleo + nivel + 10
    return (nucleo + 5) * naturaleza // 100


def estadisticas_reales(bases: dict, ivs: dict, evs: dict, nivel: int,
                        aumenta: str | None = None, disminuye: str | None = None) -> dict[str, int]:
    return {k: estadistica_real(k, bases[k], ivs[k], evs[k], nivel,
                                110 if k == aumenta else 90 if k == disminuye else 100)
            for k in STATS}
