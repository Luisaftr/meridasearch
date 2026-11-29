"""MeridaSearch live demo.

Two ways to run it:

    python demo.py                 interactive menu (the live demo)
    python demo.py --pitch         scripted end-to-end tour (no typing)

Options:
    --limit N     load only the first N rows (faster on a laptop)
    --no-color    plain text, for projectors or logs
"""

import argparse
import random
import sys
import time

from engine import SearchEngine
from module_d_history.history import Query

SCRIPTED = False


# ---------- pink terminal theme ----------
class C:
    pink = "\033[38;5;205m"
    rose = "\033[38;5;211m"
    magenta = "\033[38;5;199m"
    plum = "\033[38;5;89m"
    dim = "\033[2m"
    bold = "\033[1m"
    reset = "\033[0m"

    @classmethod
    def off(cls):
        for name in ("pink", "rose", "magenta", "plum", "dim", "bold", "reset"):
            setattr(cls, name, "")


def paint(text, color):
    return color + str(text) + C.reset


def rule(width=64):
    print(paint("  " + "─" * width, C.plum))


def title(number, text, subtitle=""):
    print()
    print(paint("  " + number + "  " + text, C.bold + C.pink))
    if subtitle:
        print(paint("     " + subtitle, C.dim))
    rule()


def ask(prompt, default):
    if SCRIPTED or not sys.stdin.isatty():
        return default
    try:
        answer = input(paint("  " + prompt + " [" + default + "]: ", C.rose)).strip()
    except EOFError:
        return default
    return answer or default


def pick_code(engine):
    """A postal code that exists in whatever slice we loaded."""
    if engine.exact("97000"):
        return "97000"
    return engine.records[0].postal_code


def pick_range(engine):
    """A range that actually returns rows for the loaded slice."""
    if engine.exact("97000"):
        return "97000-97299"
    code = int(engine.records[0].postal_code)
    return str(code) + "-" + str(code + 299)


def pick_graph(engine):
    """Mérida when the full catalog is loaded, otherwise a real hub."""
    if engine.graph is None:
        return None, None
    if engine.graph.id_of("Mérida, Yucatán") is not None:
        return "Mérida, Yucatán", "Tizimín, Yucatán"
    ranking = engine.top_municipalities(1)
    start = ranking[0][1] if ranking else engine.graph.names[0]
    reached = engine.reachable(start, 3)
    goal = reached[-1][0] if reached else start
    return start, goal


def banner():
    lines = [
        ("MeridaSearch  ·  Yucatán Data Labs", C.bold + C.rose),
        ("El catálogo postal de México, en milisegundos", C.dim),
    ]
    print()
    print(paint("  ╔" + "═" * 58 + "╗", C.pink))
    for text, color in lines:
        print(paint("  ║", C.pink) + paint(" " + text.ljust(57), color) + paint("║", C.pink))
    print(paint("  ╚" + "═" * 58 + "╝", C.pink))


# ---------- sections ----------
def show_exact(engine):
    title("1", "Búsqueda exacta por código postal", "hash table · O(1) promedio")
    code = ask("Código postal", pick_code(engine))
    start = time.perf_counter()
    rows = engine.exact(code)
    ms = (time.perf_counter() - start) * 1000
    if not rows:
        print(paint("  Sin resultados para " + code, C.magenta))
        return
    print("  " + str(len(rows)) + " colonia(s) en " + format(ms, ".3f") + " ms")
    for r in rows[:8]:
        print("   " + paint(r.postal_code, C.pink) + "  " + r.neighborhood.ljust(32)
              + " " + r.municipality + ", " + r.state)


def show_range(engine):
    title("2", "Rango de códigos postales", "BST · O(log n + k)")
    answer = ask("Rango (mín-máx)", pick_range(engine))
    low, high = [int(x) for x in answer.replace(" ", "").split("-")]
    start = time.perf_counter()
    rows = engine.range(low, high)
    ms = (time.perf_counter() - start) * 1000
    print("  " + format(len(rows), ",") + " colonias entre " + str(low) + " y "
          + str(high) + " en " + format(ms, ".3f") + " ms")
    for r in rows[:8]:
        print("   " + paint(r.postal_code, C.pink) + "  " + r.neighborhood.ljust(32)
              + " " + r.municipality)


def show_autocomplete(engine):
    title("3", "Autocompletar colonia", "trie · O(L + k), sin acentos ni mayúsculas")
    prefix = ask("Prefijo", "san")
    start = time.perf_counter()
    rows = engine.autocomplete(prefix, 10)
    ms = (time.perf_counter() - start) * 1000
    print("  " + str(len(rows)) + " sugerencia(s) para '" + prefix + "' en "
          + format(ms, ".3f") + " ms")
    for r in rows:
        print("   " + paint(r.neighborhood, C.pink).ljust(34) + " "
              + r.postal_code + "  " + r.municipality)


def show_topk(engine):
    title("4", "Top-K municipios", "min-heap de tamaño K · O(n log K)")
    k = int(ask("K", "5"))
    start = time.perf_counter()
    ranking = engine.top_municipalities(k)
    ms = (time.perf_counter() - start) * 1000
    print("  Calculado en " + format(ms, ".1f") + " ms")
    top = ranking[0][0] if ranking else 1
    for position, (count, label) in enumerate(ranking, 1):
        bar = "█" * max(1, int(count / top * 28))
        print("   " + str(position) + ". " + label.ljust(34) + format(count, ">5")
              + "  " + paint(bar, C.pink))


def show_graph(engine):
    title("5", "Grafo de municipios", "BFS por saltos + Dijkstra con pesos")
    if engine.graph is None:
        print("  (grafo desactivado)")
        return
    start_label, goal_label = pick_graph(engine)
    print(paint("  BFS desde " + start_label + " (2 saltos):", C.rose))
    for label, hops in engine.reachable(start_label, 2):
        print("   " + str(hops) + " salto(s)  " + label)
    total, route = engine.shortest_route(start_label, goal_label)
    print()
    print(paint("  Ruta más barata " + start_label + " → " + goal_label
                + " (costo " + str(total) + "):", C.rose))
    print("   " + paint(" → ".join(route), C.pink))


def show_history(engine):
    title("6", "Historial de consultas", "stack para undo/redo + queue para lote")
    history = engine.history
    low, high = [int(x) for x in pick_range(engine).split("-")]
    batch = (Query("code", pick_code(engine)), Query("prefix", "centro"),
             Query("range", (low, high)))
    for query in batch:
        history.add_pending(query)
    print("  Lote pendiente: " + str(history.pending_count()) + " consultas")
    for query, result in history.run_pending():
        print("   ejecutada " + str(query).ljust(28) + " → "
              + str(len(result)) + " resultados")
    print()
    print("  actual: " + str(history.current()))
    undone = history.undo()
    print("  undo  → " + str(undone[0] if undone else None))
    undone = history.undo()
    print("  undo  → " + str(undone[0] if undone else None))
    redone = history.redo()
    print("  redo  → " + str(redone[0] if redone else None))
    history.run(Query("code", "01000"))
    print("  nueva consulta borra el redo: can_redo = " + str(history.can_redo()))


def show_benchmark(engine):
    title("7", "Benchmark: fuerza bruta vs índices", "n = 1k / 10k / 50k / completo")
    try:
        from benchmark.runner import load_results
        data = load_results()
    except FileNotFoundError:
        print(paint("  Falta benchmark/results.json", C.magenta))
        print("  Ejecuta: python -m benchmark.runner")
        return
    labels = (("exact", "Búsqueda exacta (hash table)"),
              ("range", "Rango de códigos (BST)"),
              ("prefix", "Autocompletar (trie)"))
    for kind, label in labels:
        print()
        print(paint("  " + label, C.rose))
        print(paint("     " + "n".rjust(9) + "   fuerza bruta      índice    speedup", C.dim))
        for i, n in enumerate(data["sizes"]):
            brute = data[kind]["brute"][i] * 1e6
            index = data[kind]["index"][i] * 1e6
            speed = brute / index if index else 0
            print("     " + format(n, ">9,") + "   " + format(brute, ">10.1f") + " us  "
                  + format(index, ">8.2f") + " us  " + paint(format(speed, ">6.0f") + "x", C.pink))
    print()
    print(paint("  Gráficas: benchmark/figures/*.png", C.dim))


def show_cache(engine):
    title("8", "LRU cache delante del motor", "hash table + lista doblemente enlazada")
    rng = random.Random(11)
    unique, seen = [], set()
    for r in engine.records:
        if r.postal_code not in seen:
            seen.add(r.postal_code)
            unique.append(int(r.postal_code))
    hot = [(code, code + 999) for code in unique[:100]]
    for low, high in hot:                 # warm-up: the cache fills as users query
        engine.cached_range(low, high)
    workload = []
    for _ in range(600):
        if rng.random() < 0.95:
            workload.append(rng.choice(hot))
        else:
            start_code = rng.choice(unique)
            workload.append((start_code, start_code + 999))
    engine.cache.reset_stats()
    start = time.perf_counter()
    for low, high in workload:
        engine.cached_range(low, high)
    cached_time = time.perf_counter() - start
    hits, misses = engine.cache.hits, engine.cache.misses
    start = time.perf_counter()
    for low, high in workload:
        engine.range(low, high)
    plain_time = time.perf_counter() - start
    print("  " + str(len(workload)) + " consultas de rango, capacidad "
          + str(engine.cache.capacity))
    print("   hits " + str(hits) + "  ·  misses " + str(misses)
          + "  ·  hit rate " + paint(format(engine.cache.hit_rate(), ".1%"), C.pink))
    print("   con cache " + format(cached_time * 1000, ".1f") + " ms  vs  sin cache "
          + format(plain_time * 1000, ".1f") + " ms")
    if cached_time > 0:
        print("   speedup " + paint(format(plain_time / cached_time, ".1f") + "x", C.pink))
    print(paint("   (en búsqueda exacta el hash ya es O(1): ahí el cache no ayuda)", C.dim))


SECTIONS = (
    ("1", "Búsqueda exacta por código postal", show_exact),
    ("2", "Rango de códigos postales", show_range),
    ("3", "Autocompletar colonia", show_autocomplete),
    ("4", "Top-K municipios", show_topk),
    ("5", "Grafo: BFS y ruta más corta", show_graph),
    ("6", "Historial: undo / redo / lote", show_history),
    ("7", "Benchmark: fuerza bruta vs índices", show_benchmark),
    ("8", "LRU cache: hit rate", show_cache),
)


def pitch(engine):
    for _, _, section in SECTIONS:
        section(engine)
        if sys.stdin.isatty() and not SCRIPTED:
            input(paint("\n  [enter] para continuar...", C.dim))
        else:
            time.sleep(0.3)


def menu(engine):
    while True:
        print()
        print(paint("  MeridaSearch · menú", C.bold + C.pink))
        rule()
        for key, label, _ in SECTIONS:
            print("   " + paint(key, C.pink) + "  " + label)
        print("   " + paint("9", C.pink) + "  Recorrido completo (modo pitch)")
        print("   " + paint("0", C.pink) + "  Salir")
        choice = ask("Opción", "0")
        if choice == "0":
            print(paint("\n  ¡Gracias! — Yucatán Data Labs", C.pink))
            return
        if choice == "9":
            pitch(engine)
            continue
        for key, _, section in SECTIONS:
            if key == choice:
                section(engine)
                break
        else:
            print(paint("  Opción no válida", C.magenta))


def main():
    global SCRIPTED
    parser = argparse.ArgumentParser(description="MeridaSearch live demo")
    parser.add_argument("--pitch", action="store_true",
                        help="scripted tour, no typing")
    parser.add_argument("--limit", type=int, default=None,
                        help="load only the first N rows")
    parser.add_argument("--no-color", action="store_true")
    args = parser.parse_args()

    if args.no_color or not sys.stdout.isatty():
        C.off()
    SCRIPTED = args.pitch or not sys.stdin.isatty()

    banner()
    print(paint("  Cargando catálogo e índices...", C.dim))
    start = time.perf_counter()
    engine = SearchEngine(limit=args.limit)
    print(paint("  Listo en " + format(time.perf_counter() - start, ".1f") + "s", C.dim))
    stats = engine.stats()
    print("  " + format(stats["records"], ",") + " filas · "
          + format(stats["codes"], ",") + " códigos · "
          + format(stats["municipalities"], ",") + " municipios · "
          + format(stats["edges"], ",") + " aristas")

    if SCRIPTED:
        pitch(engine)
    else:
        menu(engine)


if __name__ == "__main__":
    main()
